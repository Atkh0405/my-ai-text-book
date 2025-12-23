import os
import openai
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
import numpy as np
from typing import List, Dict, Tuple
from dotenv import load_dotenv
import json
from pydantic import BaseModel, Field
from typechatpy import Translator

# Load environment variables
load_dotenv()

class ChatbotIntent(BaseModel):
    intent: str = Field(description="The user's intent: askQuestion, getExplanation, findDefinition, requestExample, or unknown")
    topic: str = Field(description="The topic of the query", default="")
    details: str = Field(description="Additional details about the query", default="")


class RAGEngine:
    def __init__(self):
        # Initialize OpenAI client
        self.openai_client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        # Initialize Qdrant client
        self.qdrant_available = False
        try:
            self.qdrant_client = QdrantClient(
                url=os.getenv("QDRANT_URL", "https://xxx-xxx-xxxxx.us-east-1-0.aws.cloud.qdrant.io:6333"),
                api_key=os.getenv("QDRANT_API_KEY")
            )
            # Test connection
            self.qdrant_client.get_collections()
            self.qdrant_available = True
            
            # Collection name for our textbook content
            self.collection_name = "physical_ai_textbook"
            
            # Create collection if it doesn't exist
            self._create_collection_if_not_exists()
        except Exception as e:
            print(f"Warning: Could not connect to Qdrant: {e}")
            print("Running in fallback mode without vector search.")
            self.qdrant_available = False
        
        # Initialize TypeChat translator
        try:
            # For now, we'll skip TypeChat initialization until we can properly configure it
            # The library interface may require different configuration
            self.typechat_translator = None
            print("TypeChat skipped for now - requires proper configuration")
        except Exception as e:
            print(f"Warning: Could not initialize TypeChat: {e}")
            print("Running in fallback mode without TypeChat.")
            self.typechat_translator = None
    
    def _create_collection_if_not_exists(self):
        """Create Qdrant collection if it doesn't exist"""
        if not self.qdrant_available:
            return
        try:
            self.qdrant_client.get_collection(self.collection_name)
        except:
            # Collection doesn't exist, create it
            self.qdrant_client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=1536, distance=Distance.COSINE)
            )
    
    def _get_embedding(self, text: str) -> List[float]:
        """Get embedding for text using OpenAI Ada model"""
        response = self.openai_client.embeddings.create(
            input=text,
            model="text-embedding-ada-002"
        )
        return response.data[0].embedding
    
    def index_document(self, doc_id: str, content: str, metadata: Dict = None):
        """Index a document in Qdrant"""
        if not self.qdrant_available:
            print("Skipping document indexing - Qdrant not available")
            return
        
        # Get embedding for the document
        vector = self._get_embedding(content)
        
        # Create point in Qdrant
        point = PointStruct(
            id=doc_id,
            vector=vector,
            payload={
                "content": content,
                "metadata": metadata or {}
            }
        )
        
        # Upsert point to collection
        self.qdrant_client.upsert(
            collection_name=self.collection_name,
            points=[point]
        )
    
    def process_query_with_typechat(self, query: str) -> ChatbotIntent:
        """Process user query to extract structured intent"""
        # Determine intent based on common patterns in the query
        query_lower = query.lower()
        if any(word in query_lower for word in ["what is", "define", "definition", "meaning"]):
            intent = "findDefinition"
        elif any(word in query_lower for word in ["explain", "how does", "how do"]):
            intent = "getExplanation"
        elif any(word in query_lower for word in ["example", "give example", "show example"]):
            intent = "requestExample"
        else:
            intent = "askQuestion"
        
        # Extract potential topic (first few words after common question words)
        topic = query.split('?')[0].split('.')[0]  # Take up to question mark or period
        
        return ChatbotIntent(intent=intent, topic=topic[:100])  # Limit topic length
    
    def search(self, query: str, limit: int = 5) -> List[Tuple[str, float]]:
        """Search for relevant documents"""
        if not self.qdrant_available:
            # Return empty result when Qdrant is not available
            return []
        
        # Get embedding for the query
        query_vector = self._get_embedding(query)
        
        # Search in Qdrant
        search_result = self.qdrant_client.search(
            collection_name=self.collection_name,
            query_vector=query_vector,
            limit=limit
        )
        
        # Return content and score
        return [(hit.payload["content"], hit.score) for hit in search_result]
    
    def generate_response(self, query: str, context: str) -> str:
        """Generate response using OpenAI GPT"""
        # Process the query with TypeChat to get structured intent
        intent = self.process_query_with_typechat(query)
        
        # Enhance the prompt based on the detected intent
        intent_description = f"The user wants to {intent.intent} about {intent.topic}. " if intent.topic else ""
        
        prompt = f"""
        You are an expert on Physical AI and Humanoid Robotics. {intent_description}Answer the following question based on the provided context.
        
        Context:
        {context}
        
        Question:
        {query}
        
        Please provide a comprehensive and accurate answer based on the context. If the context doesn't contain relevant information, please say so.
        """
        
        response = self.openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are an expert on Physical AI and Humanoid Robotics."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=500,
            temperature=0.7
        )
        
        return response.choices[0].message.content

# Initialize RAG engine
rag_engine = RAGEngine()