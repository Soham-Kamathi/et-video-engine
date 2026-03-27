import asyncio
import json
import os
import tempfile
from schemas import VideoBrief

async def render_video(brief: VideoBrief, job_id: str) -> str:
    """
    Spawns a subprocess to run the Remotion CLI.
    Writes the VideoBrief to a temporary JSON file to pass as --props.
    Returns the relative path to the final .mp4 file.
    """
    # 1. Write props to temp file
    # We dump the model to dict, then string
    props_dict = {"videoBrief": brief.model_dump()}
    
    # Create the output directory in frontend/public/video
    public_dir = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "public", "video", job_id)
    os.makedirs(public_dir, exist_ok=True)
    
    out_filename = f"{job_id}.mp4"
    out_filepath = os.path.join(public_dir, out_filename)
    
    props_fp = tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".json")
    try:
        json.dump(props_dict, props_fp)
        props_fp.close()
        
        # 2. Build the command
        # We need to run this from the frontend directory
        frontend_dir = os.path.join(os.path.dirname(__file__), "..", "..", "frontend")
        
        cmd = [
            "npx.cmd" if os.name == "nt" else "npx",
            "remotion",
            "render",
            "src/remotion/Root.jsx",
            "MainVideo",
            out_filepath,
            "--props",
            props_fp.name,
        ]
        
        # 3. Execute Async Subprocess
        process = await asyncio.create_subprocess_exec(
            *cmd,
            cwd=frontend_dir,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        
        stdout, stderr = await process.communicate()
        
        if process.returncode != 0:
            error_msg = stderr.decode() if stderr else "Unknown Remotion Error"
            raise RuntimeError(f"Remotion render failed with code {process.returncode}: {error_msg}")
            
    finally:
        # Cleanup temp props file
        if os.path.exists(props_fp.name):
            os.remove(props_fp.name)
            
    # 4. Return relative web URL
    return f"/video/{job_id}/{out_filename}"
