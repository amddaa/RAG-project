from graph.workflow import create_grant_graph

def test_graph():
    print("Initializing Graph...")
    app = create_grant_graph()
    
    inputs = {
        "user_input": "Title: Community Garden. Context: We want $5000 to build a garden in the city park.",
        "selected_template_schema": None,
        "user_dialogue_history": [],
        "draft_content": {},
        "retrieved_evidence": [],
        "verification_score": 0.0,
        "critique_notes": [],
    }
    
    print("Running Graph...")
    try:
        for output in app.stream(inputs):
            for key, value in output.items():
                print(f"Node '{key}' finished.")
                if key == "critic":
                    print(f"  Score: {value.get('verification_score')}")
                if key == "publisher":
                    print(f"  PDF: {value.get('final_pdf_path')}")
        print("Graph execution successful!")
    except Exception as e:
        print(f"Graph execution failed: {e}")
        raise e

if __name__ == "__main__":
    test_graph()
