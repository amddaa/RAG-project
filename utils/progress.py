"""
Shared progress callback system for real-time UI updates.

This module provides a global callback mechanism that allows
agent nodes to push progress updates to the Streamlit UI
during execution, not just after completion.
"""
from typing import Callable, Optional

# Global progress callback - set by app.py, called by agent nodes
_progress_callback: Optional[Callable[[str, Optional[str], Optional[str], Optional[dict]], None]] = None


def set_progress_callback(callback: Optional[Callable[[str, Optional[str], Optional[str], Optional[dict]], None]]):
    """
    Set the global progress callback.
    
    Args:
        callback: Function(message, agent_name, preview_content, details) that updates the UI
    """
    global _progress_callback
    _progress_callback = callback


def clear_progress_callback():
    """Clear the progress callback."""
    global _progress_callback
    _progress_callback = None


def push_progress(message: str, agent: Optional[str] = None, preview_update: Optional[str] = None, details: Optional[dict] = None):
    """
    Push a progress update to the UI.
    
    Args:
        message: The progress message to display
        agent: Optional agent name for styling
        preview_update: Optional markdown content to update the preview with
        details: Optional dict with 'label' and 'content' for expandable section
    """
    if _progress_callback:
        try:
            _progress_callback(message, agent, preview_update, details)
        except Exception as e:
            print(f"Progress callback error: {e}")
