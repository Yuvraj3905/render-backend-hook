import sys
from agent import app

def run_research(url: str, name: str = ""):
    print(f"Starting research for: {url}")
    inputs = {
        "url": url,
        "name": name or "the person at this profile",
        "retry_count": 0
    }
    
    config = {"recursion_limit": 20}
    
    for output in app.stream(inputs, config=config):
        # stream() yielding dictionary with node names as keys
        for key, value in output.items():
            print(f"Node '{key}' finished.")
            
    # Final state
    final_state = app.get_state(config).values
    
    print("\n" + "="*50)
    print("FINAL OPENING LINES:")
    print("="*50)
    for i, line in enumerate(final_state.get('opening_lines', []), 1):
        print(f"{i}. {line}")
    print("="*50)
    print("\nRESEARCH SUMMARY:")
    print(final_state.get('research_summary'))

if __name__ == "__main__":
    test_url = "https://www.linkedin.com/in/adityasaini78" # Example
    target_name = "Aditya Saini"
    run_research(test_url, target_name)
