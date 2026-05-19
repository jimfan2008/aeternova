class KnowledgeError(Exception): pass

class CollectionNotFoundError(KnowledgeError): pass

class DimensionMismatchError(KnowledgeError): pass

class IndexNotReadyError(KnowledgeError): pass

class KnowledgeNotFoundError(KnowledgeError): pass

class ValidationError(KnowledgeError): pass

class VersionConflictError(KnowledgeError): pass

class VersionNotFoundError(KnowledgeError): pass

class GraphBuilderError(KnowledgeError): pass

class CypherSyntaxError(KnowledgeError): pass

class QueryTimeoutError(KnowledgeError): pass

class HybridSearchError(KnowledgeError): pass

class SyncWriterError(KnowledgeError): pass

class PermissionDenied(KnowledgeError): pass

class SystemKnowledgeError(KnowledgeError): pass

class QueryTransformError(KnowledgeError): pass
