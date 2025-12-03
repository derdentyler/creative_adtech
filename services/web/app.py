"""Gradio Web UI application."""

import os
import time
import httpx
import gradio as gr
from typing import Optional, Tuple, List
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# API URL from environment or default
API_URL = os.getenv("API_URL", "http://api:8000")


def generate_creative(brief: str) -> Tuple[str, Optional[str], Optional[dict]]:
    """Generate creative from brief."""
    if not brief or not brief.strip():
        return "Please provide a brief", None, None
    
    try:
        # Start generation
        with httpx.Client(timeout=30.0) as client:
            response = client.post(
                f"{API_URL}/api/v1/creative/generate",
                json={"brief": brief}
            )
            response.raise_for_status()
            result = response.json()
            campaign_id = result["campaign_id"]
        
        # Poll for completion
        status = "pending"
        max_wait = 600  # 10 minutes max
        wait_time = 0
        poll_interval = 5
        
        while status in ["pending", "running"] and wait_time < max_wait:
            time.sleep(poll_interval)
            wait_time += poll_interval
            
            with httpx.Client(timeout=10.0) as client:
                response = client.get(f"{API_URL}/api/v1/creative/{campaign_id}")
                if response.status_code == 200:
                    data = response.json()
                    status = data["status"]
                    if status == "completed":
                        return format_results(data, campaign_id)
                    elif status == "failed":
                        return f"Generation failed. Please try again.", None, None
        
        if wait_time >= max_wait:
            return f"Generation is taking longer than expected. Check status with Campaign ID: {campaign_id}", None, None
        
        return "Generation in progress...", None, None
    
    except httpx.HTTPError as e:
        return f"API Error: {str(e)}", None, None
    except Exception as e:
        return f"Error: {str(e)}", None, None


def format_results(data: dict, campaign_id: int) -> Tuple[str, Optional[str], Optional[dict]]:
    """Format results for display."""
    # Build HTML content
    html_content = f"""
    <div style="font-family: Arial, sans-serif;">
        <h2>Campaign #{campaign_id}</h2>
        <p><strong>Brief:</strong> {data['brief']}</p>
        <p><strong>Status:</strong> {data['status']}</p>
        
        <h3>Generated Prompts ({len(data['prompts'])}):</h3>
        <ol>
    """
    
    for prompt in data['prompts']:
        html_content += f"<li>{prompt['text']}</li>"
    
    html_content += "</ol>"
    
    # Evaluations table
    if data['evaluations']:
        html_content += """
        <h3>Evaluations:</h3>
        <table border="1" cellpadding="10" style="border-collapse: collapse; width: 100%;">
            <tr>
                <th>Rank</th>
                <th>pCTR</th>
                <th>Reasoning</th>
                <th>Image</th>
            </tr>
        """
        
        for idx, eval_data in enumerate(data['evaluations'], 1):
            is_best = "⭐ BEST" if eval_data.get('is_best') else ""
            image_url = f"{API_URL}/api/v1/creative/{campaign_id}/images/{eval_data.get('image_id', '')}"
            html_content += f"""
            <tr>
                <td>{idx} {is_best}</td>
                <td>{eval_data['pctr']:.3f}</td>
                <td>{eval_data['reasoning'][:200]}...</td>
                <td><img src="{image_url}" width="200" /></td>
            </tr>
            """
        
        html_content += "</table>"
    
    html_content += "</div>"
    
    # Get best creative image
    best_image_url = None
    if data.get('best_creative') and data['best_creative'].get('image_id'):
        best_image_url = f"{API_URL}/api/v1/creative/{campaign_id}/images/{data['best_creative']['image_id']}"
    
    # Create gallery data from evaluations (they have image_id)
    gallery_data = []
    for eval_data in data.get('evaluations', []):
        if eval_data.get('image_id'):
            image_url = f"{API_URL}/api/v1/creative/{campaign_id}/images/{eval_data['image_id']}"
            gallery_data.append((image_url, f"pCTR: {eval_data['pctr']:.3f} - {eval_data['prompt'][:50]}..."))
    
    return html_content, best_image_url, gallery_data if gallery_data else None


def get_history() -> str:
    """Get generation history."""
    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.get(f"{API_URL}/api/v1/history")
            response.raise_for_status()
            history = response.json()
        
        if not history:
            return "No history available."
        
        html_content = """
        <div style="font-family: Arial, sans-serif;">
            <h2>Generation History</h2>
            <table border="1" cellpadding="10" style="border-collapse: collapse; width: 100%;">
                <tr>
                    <th>ID</th>
                    <th>Brief</th>
                    <th>Status</th>
                    <th>Created</th>
                </tr>
        """
        
        for item in history:
            html_content += f"""
            <tr>
                <td>{item['id']}</td>
                <td>{item['brief']}</td>
                <td>{item['status']}</td>
                <td>{item['created_at']}</td>
            </tr>
            """
        
        html_content += "</table></div>"
        return html_content
    
    except Exception as e:
        return f"Error loading history: {str(e)}"


# Create Gradio interface
with gr.Blocks(title="Creativa Assistant", theme=gr.themes.Soft()) as demo:
    gr.Markdown("# 🎨 Creativa Assistant")
    gr.Markdown("Multi-step creative generation and evaluation using open source models")
    
    with gr.Tabs():
        with gr.TabItem("Generate"):
            with gr.Row():
                with gr.Column():
                    brief_input = gr.Textbox(
                        label="Creative Brief",
                        placeholder="Describe what you want to generate...",
                        lines=5
                    )
                    generate_btn = gr.Button("Generate Creative", variant="primary")
                
                with gr.Column():
                    status_output = gr.HTML(label="Status")
            
            with gr.Row():
                best_image = gr.Image(label="Best Creative", type="filepath")
            
            with gr.Row():
                gallery = gr.Gallery(
                    label="All Generated Images",
                    show_label=True,
                    elem_id="gallery",
                    columns=3,
                    rows=2,
                    height="auto"
                )
        
        with gr.TabItem("History"):
            history_btn = gr.Button("Refresh History")
            history_output = gr.HTML(label="History")
    
    # Event handlers
    generate_btn.click(
        fn=generate_creative,
        inputs=[brief_input],
        outputs=[status_output, best_image, gallery]
    )
    
    history_btn.click(
        fn=get_history,
        outputs=[history_output]
    )


if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860, share=False)

