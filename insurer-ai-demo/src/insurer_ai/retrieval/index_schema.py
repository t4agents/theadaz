"""Azure AI Search index definition shared by ingestion (writes) and retrieval (reads)."""

from azure.search.documents.indexes.models import (
    HnswAlgorithmConfiguration,
    SearchableField,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    SemanticConfiguration,
    SemanticField,
    SemanticPrioritizedFields,
    SemanticSearch,
    SimpleField,
    VectorSearch,
    VectorSearchProfile,
)


class Fields:
    ID = "id"
    DOC_ID = "doc_id"
    TITLE = "title"
    CONTENT = "content"
    SOURCE_URL = "source_url"
    CHUNK_INDEX = "chunk_index"
    ALLOWED_GROUPS = "allowed_groups"
    VECTOR = "content_vector"


HNSW_CONFIG = "hnsw-config"
VECTOR_PROFILE = "vector-profile"
SEMANTIC_CONFIG = "semantic-config"


def build_index(name: str, dimensions: int, use_semantic: bool) -> SearchIndex:
    fields = [
        SimpleField(name=Fields.ID, type=SearchFieldDataType.String, key=True),
        SimpleField(name=Fields.DOC_ID, type=SearchFieldDataType.String, filterable=True),
        SearchableField(name=Fields.TITLE, type=SearchFieldDataType.String),
        SearchableField(name=Fields.CONTENT, type=SearchFieldDataType.String),
        SimpleField(name=Fields.SOURCE_URL, type=SearchFieldDataType.String),
        SimpleField(name=Fields.CHUNK_INDEX, type=SearchFieldDataType.Int32),
        SearchField(
            name=Fields.ALLOWED_GROUPS,
            type=SearchFieldDataType.Collection(SearchFieldDataType.String),
            filterable=True,
        ),
        SearchField(
            name=Fields.VECTOR,
            type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
            searchable=True,
            vector_search_dimensions=dimensions,
            vector_search_profile_name=VECTOR_PROFILE,
        ),
    ]
    vector_search = VectorSearch(
        algorithms=[HnswAlgorithmConfiguration(name=HNSW_CONFIG)],
        profiles=[
            VectorSearchProfile(name=VECTOR_PROFILE, algorithm_configuration_name=HNSW_CONFIG)
        ],
    )
    semantic_search = None
    if use_semantic:
        semantic_search = SemanticSearch(
            configurations=[
                SemanticConfiguration(
                    name=SEMANTIC_CONFIG,
                    prioritized_fields=SemanticPrioritizedFields(
                        title_field=SemanticField(field_name=Fields.TITLE),
                        content_fields=[SemanticField(field_name=Fields.CONTENT)],
                    ),
                )
            ]
        )
    return SearchIndex(
        name=name, fields=fields, vector_search=vector_search, semantic_search=semantic_search
    )
