#from langchain_community.embeddings import SentenceTransformerEmbeddings
from langchain_community.embeddings.sentence_transformer import SentenceTransformerEmbeddings

import config

def embedding_model():

    embedding_model = SentenceTransformerEmbeddings(
        model_name=config.emb_model_name,
        cache_folder=config.cache_dir,
        # SentenceTransformer는 torch_dtype 인자를 받지 않으므로 장치만 지정
        model_kwargs={"device": config.device},
        encode_kwargs={
            "normalize_embeddings": True,
            "prompt_name": "query"   # 자동으로 query prefix 적용하도록
        }
)
    return embedding_model
