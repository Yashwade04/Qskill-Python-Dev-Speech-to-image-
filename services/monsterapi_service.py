import os
import time
import requests
import uuid
from config import Config

class MonsterAPIService:
    def __init__(self):
        self.api_key = Config.MONSTER_API_KEY
        self.base_url = Config.MONSTER_API_URL
        
        # Determine if we are in mock mode (no key configured)
        self.is_mock_mode = not self.api_key or "mock" in self.api_key.lower() or "YOUR_API_KEY" in self.api_key
        if self.is_mock_mode:
            print("WARNING: MonsterAPI Key is not configured. Running in MOCK MODE.")

    def submit_task(self, prompt, negative_prompt="", samples=1, model="txt2img"):
        """
        Submits an image generation task to MonsterAPI.
        Returns:
            process_id (str): The ID of the submitted process.
        """
        if self.is_mock_mode:
            mock_id = str(uuid.uuid4())
            print(f"[MOCK] Submitted task. Mock Process ID: {mock_id}")
            return mock_id

        url = f"{self.base_url}/apis/add-task"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": model,
            "data": {
                "prompt": prompt,
                "negprompt": negative_prompt,
                "samples": int(samples),
                "steps": 30,
                "aspect_ratio": "square"
            }
        }

        # Simple retry loop
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = requests.post(url, json=payload, headers=headers, timeout=15)
                if response.status_code == 401:
                    raise ValueError("Unauthorized: Invalid MonsterAPI Key.")
                
                response.raise_for_status()
                data = response.json()
                process_id = data.get("process_id")
                if not process_id:
                    raise KeyError("Response did not contain 'process_id'")
                
                return process_id
            except (requests.RequestException, ValueError, KeyError) as e:
                print(f"Attempt {attempt + 1} failed: {e}")
                if attempt == max_retries - 1:
                    raise RuntimeError(f"Failed to submit task to MonsterAPI after {max_retries} attempts: {e}")
                time.sleep(2)

    def check_status(self, process_id):
        """
        Checks the status of an ongoing task.
        """
        if self.is_mock_mode:
            # Simulated progress
            return {
                "process_id": process_id,
                "status": "COMPLETED",
                "result": {
                    "output": [
                        "https://picsum.photos/512/512?random=1",
                        "https://picsum.photos/512/512?random=2",
                        "https://picsum.photos/512/512?random=3",
                        "https://picsum.photos/512/512?random=4"
                    ]
                }
            }

        url = f"{self.base_url}/apis/task-status"
        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }
        params = {
            "process_id": process_id
        }

        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error checking status for process {process_id}: {e}")
            return {"status": "ERROR", "message": str(e)}

    def poll_and_get_results(self, process_id, timeout=120, interval=4):
        """
        Polls the MonsterAPI status endpoint until the task is complete or times out.
        Returns:
            urls (list): List of generated image URLs.
        """
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            status_data = self.check_status(process_id)
            status = status_data.get("status")
            print(f"Task status: {status} (Elapsed: {int(time.time() - start_time)}s)")

            if status == "COMPLETED":
                result = status_data.get("result", {})
                output = result.get("output", [])
                
                # Normalize output to list
                if isinstance(output, str):
                    output = [output]
                
                if not output:
                    raise RuntimeError("API returned COMPLETED but no image output URLs were found.")
                
                return output
            
            elif status in ["FAILED", "ERROR"]:
                error_msg = status_data.get("message", "Unknown API error.")
                raise RuntimeError(f"MonsterAPI task failed: {error_msg}")
            
            time.sleep(interval)
            
        raise TimeoutError("Timed out waiting for MonsterAPI to generate images.")

    def download_images(self, urls, output_dir, prefix=""):
        """
        Downloads images from the provided URLs and saves them locally.
        Returns:
            local_paths (list): List of relative paths (relative to static) of the saved files.
        """
        os.makedirs(output_dir, exist_ok=True)
        local_paths = []

        for idx, url in enumerate(urls):
            filename = f"{prefix}_{idx}_{str(uuid.uuid4())[:8]}.png"
            filepath = os.path.join(output_dir, filename)

            try:
                # If in mock mode and using picsum, add delay and fetch standard images
                # Header helps bypass user-agent blocks if any
                headers = {"User-Agent": "Mozilla/5.0"}
                
                # Fetch image
                response = requests.get(url, headers=headers, timeout=15)
                response.raise_for_status()
                
                with open(filepath, "wb") as f:
                    f.write(response.content)
                
                # Store path relative to Flask's static directory
                relative_path = f"generated_images/{filename}"
                local_paths.append(relative_path)
            except Exception as e:
                print(f"Failed to download image {url}: {e}")
                # Don't fail the whole process if one image download fails, just continue

        if not local_paths:
            raise RuntimeError("Failed to download any of the generated images.")

        return local_paths
