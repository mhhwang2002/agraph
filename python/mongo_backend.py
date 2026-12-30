"""PyMongo implementation of the P5 transactional storage boundary."""
if __package__:
    from .agraph import GraphError
    from .storage import GraphStorageAdapter
else:
    from agraph import GraphError
    from storage import GraphStorageAdapter


class _MongoUnit:
    def __init__(self, collections, session):
        self._collections, self._session = collections, session

    def find_one(self, name, query):
        return self._collections[name].find_one(query, session=self._session)

    def find(self, name, query):
        return list(self._collections[name].find(query, session=self._session))

    def insert_one(self, name, document):
        self._collections[name].insert_one(document, session=self._session)

    def replace_one(self, name, query, document):
        return self._collections[name].replace_one(
            query, document, session=self._session).matched_count == 1

    def delete_one(self, name, query):
        if self._collections[name].delete_one(query, session=self._session).deleted_count != 1:
            raise GraphError("STORAGE_CORRUPT")


class MongoBackend:
    """Use a dedicated namespace; all graph reads and writes share one session."""

    def __init__(self, database, *, prefix="agraph_"):
        import re
        from pymongo import ReadPreference
        from pymongo.collation import Collation
        from pymongo.read_concern import ReadConcern
        from pymongo.write_concern import WriteConcern

        if type(prefix) is not str or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,39}", prefix):
            raise GraphError("INVALID_ARGUMENT")
        self._client = database.client
        hello = self._client.admin.command("hello")
        if not hello.get("setName") and hello.get("msg") != "isdbgrid":
            raise GraphError("UNSUPPORTED_STORAGE_TOPOLOGY")
        database = database.with_options(read_preference=ReadPreference.PRIMARY,
                                         write_concern=WriteConcern("majority", j=True))
        self._read = ReadConcern("snapshot")
        self._write = WriteConcern("majority", j=True)
        self._primary = ReadPreference.PRIMARY
        # Provision outside transactions (including on fresh databases).
        # Reject pre-existing non-simple collection collations.
        names = ("graphs", "schemas", "entities", "vertices", "edges", "allocated_ids")
        self._collections = {}
        for name in names:
            collection_name = prefix + name
            options = list(database.list_collections(filter={"name": collection_name}))
            if not options:
                from pymongo.errors import CollectionInvalid, OperationFailure
                try:
                    database.create_collection(collection_name, collation=Collation("simple"))
                except CollectionInvalid:
                    pass  # Concurrent provisioning; inspect actual collection below.
                except OperationFailure as exc:
                    if exc.code != 48:  # NamespaceExists
                        raise
                options = list(database.list_collections(filter={"name": collection_name}))
            if (len(options) != 1 or options[0].get("type") != "collection" or
                    options[0].get("options", {}).get("collation", {}).get("locale", "simple") != "simple"):
                raise GraphError("UNSUPPORTED_STORAGE_CONFIGURATION")
            c = database[collection_name]
            self._collections[name] = c
            if name in ("entities", "vertices", "edges", "allocated_ids"):
                c.create_index([("graphId", 1), ("id", 1)], unique=True, name="graph_entity_unique")
            if name == "entities":
                c.create_index([("graphId", 1), ("kind", 1)], name="graph_kind")
            if name in ("entities", "edges"):
                c.create_index([("graphId", 1), ("src", 1)], name="graph_source")
                c.create_index([("graphId", 1), ("dst", 1)], name="graph_destination")

    def transact(self, work, *, write=False):
        from bson.errors import BSONError
        from pymongo.errors import (PyMongoError, ConnectionFailure, DuplicateKeyError,
                                    OperationFailure)
        callback_completed = False
        try:
            with self._client.start_session() as session:
                def callback(s):
                    nonlocal callback_completed
                    callback_completed = False
                    result = work(_MongoUnit(self._collections, s))
                    callback_completed = True
                    return result
                return session.with_transaction(callback, read_concern=self._read,
                                                write_concern=self._write,
                                                read_preference=self._primary)
        except PyMongoError as exc:
            # Never report success for an unacknowledged commit. The driver may
            # retry the callback, so it must have no external side effects.
            if write and (exc.has_error_label("UnknownTransactionCommitResult") or
                          isinstance(exc, ConnectionFailure) or callback_completed):
                code = "COMMIT_OUTCOME_UNKNOWN"
            elif isinstance(exc, DuplicateKeyError) or exc.has_error_label("TransientTransactionError") or (
                    isinstance(exc, OperationFailure) and exc.code in (112, 251)):
                code = "REVISION_CONFLICT"
            else:
                code = "STORAGE_IO_ERROR"
            raise GraphError(code) from exc
        except BSONError as exc:
            raise GraphError("STORAGE_IO_ERROR") from exc


class MongoStorageAdapter(GraphStorageAdapter):
    """Bind GraphStorageAdapter to a caller-owned PyMongo database/client."""

    def __init__(self, database, *, prefix="agraph_", query_mode="verified"):
        super().__init__(MongoBackend(database, prefix=prefix), query_mode=query_mode)
