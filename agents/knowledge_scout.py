from typing import Dict, Any, List
from state.grant_state import GrantProposalState
from rag.retriever import get_default_retriever, RetrievalError
from rag.llm import generate
from utils.progress import push_progress


def build_contextual_query(field: str, desc: str, collected_info: dict, user_input: str) -> str:
    """
    Build a search query that focuses on the SECTION TYPE and DESCRIPTION.
    
    NOTE: accepted best practice is to search for the *structure/style* of the section
    rather than the user's specific topic (which likely doesn't exist in the training set).
    Searching for 'Ethernet' in a DB of biomedical grants just finds IT support pages.
    """
    # Strong query for the section structure and intent
    query = f"Grant Proposal Section: {field}. Purpose: {desc}"
    return query


def knowledge_scout_node(state: GrantProposalState) -> Dict[str, Any]:
    """
    Node C: The Knowledge Scout.
    Retrieves evidence from the vector store for each section of the proposal.
    Uses user's topic, institution, and goals to build contextual queries.
    """
    schema = state.get("selected_template_schema", {})
    collected_info = state.get("collected_info", {})
    user_input = state.get("user_input", "")
    retrieved_evidence = []
    logs = []
    
    header_msg = "--- Knowledge Scout: Searching for Evidence ---"
    print(header_msg)
    logs.append(header_msg)
    
    # Show context being used
    topic = collected_info.get("topic", "Not specified")
    institution = collected_info.get("institution", "Not specified")
    context_info = f"Topic: {topic}\nInstitution: {institution}"
    push_progress(f"🔍 **Knowledge Scout**\n\n{header_msg}\n\n{context_info}", "knowledge_scout")
    
    try:
        retriever = get_default_retriever()
        retriever.ensure_assets()
        
        for field, desc in schema.items():
            # Build contextual query using user's info
            query = build_contextual_query(field, desc, collected_info, user_input)
            
            search_msg = f"Searching for: {field}"
            query_preview = f"Query: '{query[:60]}...'" if len(query) > 60 else f"Query: '{query}'"
            print(f"{search_msg} | {query_preview}")
            logs.append(f"{search_msg} | {query_preview}")
            push_progress(f"🔍 {search_msg}\n_{query_preview}_", "knowledge_scout")
            
            results = retriever.search(query, top_k=3)
            
            for res in results:
                res['for_field'] = field  # Tag the result
                res['query_used'] = query  # Store query for debugging
                retrieved_evidence.append(res)
                
    except RetrievalError as e:
        error_msg = f"Retrieval Error: {e}"
        print(error_msg)
        logs.append(error_msg)
        push_progress(f"❌ {error_msg}", "knowledge_scout")
        pass
    
    # Final summary
    summary = f"✅ Found {len(retrieved_evidence)} relevant documents for {len(schema)} sections"
    push_progress(summary, "knowledge_scout")
        
    return {
        "retrieved_evidence": retrieved_evidence,
        "activity_log": logs
    }
