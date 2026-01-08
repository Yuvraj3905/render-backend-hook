import os
from typing import Annotated, TypedDict, List
from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_community.tools.tavily_search import TavilySearchResults
from langgraph.graph import StateGraph, END

load_dotenv()

# --- State Definition ---
class AgentState(TypedDict):
    url: str
    name: str
    company_url: str  # NEW: Company website context
    product_name: str
    product_description: str
    product_url: str
    search_results: str
    research_summary: str
    opening_lines: List[str]
    critic_feedback: str
    retry_count: int

# --- Nodes ---

def search_node(state: AgentState):
    """
    SEARCH NODE: Hyper-targeted search for LinkedIn activity and Company context.
    1. Search for recent LinkedIn posts/activity of the person.
    2. Search for company mission, news, and milestones.
    """
    print("--- SEARCH NODE (PIVOTED) ---")
    tavily = TavilySearchResults(max_results=8)
    
    url = state.get("url", "")
    name = state.get("name", "").strip()
    company_url = state.get("company_url", "").strip()
    
    # Auto-extract name if missing and CLEAN it
    if not name and "/in/" in url:
        slug = url.split("/in/")[1].strip("/").split("?")[0].split("/")[0]
        # Remove trailing alphanumeric IDs often found in LinkedIn slugs (e.g., -8264374b)
        import re
        clean_slug = re.sub(r'-[a-z0-9]{8,10}$', '', slug)
        name = clean_slug.replace("-", " ").title()
    
    if not name: name = "Target Professional"

    # Query 1: HYPER-TARGETED LinkedIn Search
    linkedin_query = f"site:linkedin.com \"{url}\" current role experience recent activity"
    
    # Query 2: Broader Company Research (Less restrictive than site: search)
    company_query = ""
    if company_url:
        # Extract name from URL if possible for a cleaner search
        domain = company_url.replace('https://','').replace('http://','').strip('/').split('/')[0]
        company_query = f"\"{domain}\" company mission about us what we do latest milestones news"
    else:
        company_query = f"{name} current company mission and news"

    print(f"DEBUG: Profile Search: {linkedin_query}")
    print(f"DEBUG: Company Search: {company_query}")
    
    li_results = []
    co_results = []
    
    try:
        # Get specific profile content
        li_results = tavily.invoke({"query": linkedin_query})
        
        # Get Company Context
        co_results = tavily.invoke({"query": company_query})
        
        # Format results with clear section headers
        formatted = "--- SECTION: INDIVIDUAL RESEARCH ---\n"
        if li_results:
            for r in li_results:
                formatted += f"Source: {r['url']}\nContent: {r['content']}\n\n"
        else:
            formatted += "No specific profile data found.\n\n"
            
        formatted += "--- SECTION: COMPANY RESEARCH ---\n"
        if co_results:
            for r in co_results:
                formatted += f"Source: {r['url']}\nContent: {r['content']}\n\n"
        else:
            formatted += "No specific company data found.\n\n"
            
        return {"search_results": formatted, "name": name}
    except Exception as e:
        print(f"ERROR in Search Node: {e}")
        return {"search_results": f"Error during search: {str(e)}", "name": name}

def analysis_node(state: AgentState):
    """
    ANALYSIS NODE: Processes INDIVIDUAL and COMPANY research.
    Bridges the lead's role/activity with the company's mission.
    """
    print("--- ANALYSIS NODE (SECTIONED) ---")
    llm = ChatGroq(model="llama-3.3-70b-versatile")
    
    prompt = f"""
    TARGET LEAD: {state.get('name')}
    LinkedIn URL: {state.get('url')}
    COMPANY WEBSITE: {state.get('company_url', 'Not provided')}

    SEARCH DATA:
    {state['search_results']}
    
    TASK:
    1. Identify INDIVIDUAL TRIGGERS: Current role, specific posts, or expertise mentioned in the 'INDIVIDUAL RESEARCH' section.
    2. Identify COMPANY MISSION: What does the company do and what are its goals, from the 'COMPANY RESEARCH' section.
    3. VALIDATE: If the individual data clearly belongs to a different person (wrong name/role), ignore that specific part.
    
    STRICT RULE: If no specific LinkedIn posts are found, focus on their role at the company and how it relates to the company's mission.
    
    Output a punchy summary including:
    - Verified Current Role:
    - Key Trigger/Post (or 'None found'):
    - Company Mission/Goal:
    """
    response = llm.invoke(prompt)
    return {"research_summary": response.content}

def copywriter_node(state: AgentState):
    """
    COPYWRITER NODE: Generates 3 outreach messages based on role/company mission.
    """
    print("--- COPYWRITER NODE (ROLE-MISSION BRIDGE) ---")
    llm = ChatGroq(model="llama-3.3-70b-versatile")
    
    product_context = f"""
    SENDER'S PRODUCT: {state.get('product_name', 'N/A')}
    WHAT IT DOES: {state.get('product_description', 'N/A')}
    """
    
    research_summary = state['research_summary']
    
    prompt = f"""
    Task: Write 3 versions of a SHORT LinkedIn outreach message to {state.get('name')}.
    
    YOUR IDENTITY: You are a human professional working at {state.get('product_name')}.
    
    STRICT RULES:
    1. MAX 4 LINES: Absolutely 4 lines or fewer.
    2. THE HOOK: If a 'Key Trigger' is found, start with it. If not, start with their 'Verified Current Role' and its importance.
    3. THE BRIDGE: Connect their specific role/tasks to the 'Company Mission' found, then bridge to {state.get('product_name')}.
    4. ZERO HALLUCINATION: Only use facts from the VERIFIED RESEARCH below.
    5. NO AI-ISMS: No "Hope you're well", "I saw your profile". Just direct.

    CONTEXT DATA:
    {product_context}
    
    VERIFIED RESEARCH:
    {research_summary}
    
    Tone: Direct, professional, and hyper-relevant.
    Formatting: 3 messages separated by "---END_MESSAGE---". No numbering.
    """
    response = llm.invoke(prompt)
    messages = [msg.strip() for msg in response.content.split("---END_MESSAGE---") if msg.strip()]
    return {"opening_lines": messages[:3]}

def critic_node(state: AgentState):
    """Check for AI-isms and force rewrite if needed."""
    print("--- CRITIC NODE ---")
    llm = ChatGroq(model="llama-3.3-70b-versatile")
    
    lines_str = "\n".join(state['opening_lines'])
    prompt = f"""
    Review these opening lines for "AI-isms" or generic corporate fluff.
    Common AI-isms to avoid: "I hope this email finds you well", "In today's fast-paced world", "I was impressed by", "It's interesting to note".
    
    Opening Lines:
    {lines_str}
    
    If the lines are free of generic fluff and feel authentic, reply with 'PASSED'.
    If they need improvement, provide specific feedback on what to change.
    """
    response = llm.invoke(prompt)
    feedback = response.content.strip()
    
    if "PASSED" in feedback.upper():
        return {"critic_feedback": "PASSED"}
    else:
        return {"critic_feedback": feedback, "retry_count": state.get("retry_count", 0) + 1}

# --- Conditional Logic ---

def should_continue(state: AgentState):
    if state.get("critic_feedback") == "PASSED" or state.get("retry_count", 0) >= 2:
        return END
    return "copywriter"

# --- Graph Construction ---

workflow = StateGraph(AgentState)

workflow.add_node("search", search_node)
workflow.add_node("analysis", analysis_node)
workflow.add_node("copywriter", copywriter_node)
workflow.add_node("critic", critic_node)

workflow.set_entry_point("search")
workflow.add_edge("search", "analysis")
workflow.add_edge("analysis", "copywriter")
workflow.add_edge("copywriter", "critic")

workflow.add_conditional_edges(
    "critic",
    should_continue,
    {
        "copywriter": "copywriter",
        END: END
    }
)

app = workflow.compile()
