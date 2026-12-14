# Retrieval Augmented Generation basics

Retrieval augmented generation (RAG) combines an information retrieval
system with a language model. Documents are split into chunks, each chunk
is embedded into a vector, and the embeddings are stored in an index. When
a user asks a question, the question is embedded and the most similar
chunks are retrieved by cosine similarity. The retrieved context is then
passed to the language model, which answers using only that context and
cites the source documents. RAG reduces hallucination because answers are
grounded in retrieved text, and it lets the knowledge base be updated
without retraining the model. Good chunking strategy and ranking quality
matter more than the choice of language model in most RAG systems.
