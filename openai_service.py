from talon import Module,actions
import requests
import os

mod = Module()

# Set your OpenAI API key
API_KEY = os.getenv("OPENAI_API_KEY")

@mod.action_class
class Actions:
    def get_result_from_open_ai(value: str,prompt: str) -> str:
        """Get a response for the given value using OpenAI"""
        print(prompt, value)
        if value is None or value.strip() == "":
            value = actions.edit.selected_text()
        #print("API_KEY:", API_KEY)
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}"
        }
        data = {
            "model": "gpt-5.4-mini",
            "messages": [
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": f"{prompt} '{value}':"}
            ],
            "max_completion_tokens": 600
        }
        response = requests.post("https://api.openai.com/v1/chat/completions", headers=headers, json=data)
        response_json = response.json()
        print(response_json)

        if 'choices' in response_json and len(response_json['choices']) > 0:
            return response_json['choices'][0]['message']['content'].strip()
        else:
            return "No choices available"  # Example default value
    


    def analyse_image_with_open_ai(image_base64: str, prompt: str) -> str:
        """Analyse a PNG image with the configured OpenAI vision model."""
        if not API_KEY:
            raise RuntimeError("OPENAI_API_KEY is not configured")
        if not image_base64:
            raise ValueError("An image is required")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}"
        }
        data = {
            "model": "gpt-5.4-mini",
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a precise visual-analysis assistant. "
                        "Follow the requested output schema exactly. "
                        "Never invent objects or coordinates."
                    )
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{image_base64}",
                                "detail": "high"
                            }
                        }
                    ]
                }
            ],
            "max_completion_tokens": 1800,
            "response_format": {"type": "json_object"}
        }
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers=headers,
            json=data,
            timeout=120
        )
        response.raise_for_status()
        response_json = response.json()
        choices = response_json.get("choices", [])
        if not choices:
            raise RuntimeError(f"OpenAI returned no choices: {response_json}")
        content = choices[0].get("message", {}).get("content")
        if not content:
            raise RuntimeError(f"OpenAI returned an empty response: {response_json}")
        return content.strip()
