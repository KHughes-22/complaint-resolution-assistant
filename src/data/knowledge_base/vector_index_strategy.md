# Vector Index Strategy

## Vector Index

Purpose: Semantic similarity search against chunk embeddings.

- Generate an embedding from each chunk's text.
- Rank eligible chunks by vector similarity.

Indexed Fields:

- Chunk_text


## Text Index

Purpose: Keyword search. 

- Searches chunk text based on keyword search results.

Indexed fields:
- title
- section_name


## Metadata Index

Purpose: Filtering and compliance. 

Fields:
- source_id
- version
- effective_date
- access_label
- document_type


## Filtering Rules

- Restrict retrieval to access labels the user is authorized to read.
- Apply access restrictions to both vector and keyword searches.
- Unauthorized chunks will not enter the LLM context.
- Exclude documents with missing or unknown access labels.

## Citation Requirements

- each chunk returned to the user should contain the policy document that
it was retrieved from
- each chunk returned to the user should contain the section name it is
referencing
- the chunk that is being returned should contain the version of the document
- the chunk that is being returned should contain the doucment's source id
and reference the documents title.

