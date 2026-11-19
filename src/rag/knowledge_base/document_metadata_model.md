# Metadata Model

## Document Fields
| Field | Description | 
|---------|-------------| 
| source_id  | Unique document identifier | 
| title  | Document title | 
| version  | Document version | 
| effective_date  | Date document becomes active | 
| document_type | Procedure, Guide, Matrix etc.  | 
| access_label | Internal, Restricted  | 
| filename | Physical file name | 
| checksum  | Detect document changes | 
| ingestion_date | Date added to KB| 

## Chunk Fields
| Field | Description | 
|---------|-------------| 
| chunk_id | Unique chunk identifier | 
| source_id | Original document ID | 
| section_name | Document heading | 
| sequence_number | Position in document | 
| text | Chunk content | 
| access_label | Security label | 
| version | Source version | 

## Validation Rules
- source_id cannot be empty
- source_id must be unique 
- version is mandatory 
- effective_date must be a valid date 
- access_label must be Internal or Restricted 
- filename must exist 
- checksum must be generated 
- a chunk version must be the same version as its parent

## Access Filtering
- a chunk will have the same access level as its parent document
- a chunk or document is only able to be accessed if the user trying to 
access the chunk or doucment has the neccisarry access level
- a chunk or document must be excluded if the access level of the user
does not meet the access level of the user

## Citation Mapping
- each chunk returned to the user should contain the policy document that
it was retrieved from
- each chunk returned to the user should contain the section name it is
referencing
- the chunk that is being returned should contain the version of the document
- the chunk that is being returned should contain the doucment's source id
and reference the documents title.