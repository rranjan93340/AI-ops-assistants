import json
from typing import Dict, Any, Optional
import openai
import google.generativeai as genai
from tenacity import retry, stop_after_attempt, wait_exponential
from config.settings import settings, LLMProvider

class LLMClient:
    def __init__(self):
        self.provider = settings.llm_provider
        
        if self.provider == LLMProvider.OPENAI:
            if not settings.openai_api_key:
                raise ValueError("OpenAI API key not configured")
            self.client = openai.OpenAI(
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url
            )
            self.model = settings.openai_model
        elif self.provider == LLMProvider.GEMINI:
            if not settings.gemini_api_key:
                raise ValueError("Gemini API key not configured")
            genai.configure(api_key=settings.gemini_api_key)
            self.model = genai.GenerativeModel(settings.gemini_model)
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    async def generate(self, prompt: str, system_prompt: str = None, json_mode: bool = False) -> str:
        """Generate response from LLM"""
        
        if self.provider == LLMProvider.OPENAI:
            return await self._generate_openai(prompt, system_prompt, json_mode)
        elif self.provider == LLMProvider.GEMINI:
            return await self._generate_gemini(prompt, system_prompt, json_mode)
    
    async def _generate_openai(self, prompt: str, system_prompt: str = None, json_mode: bool = False) -> str:
        """Generate response using OpenAI"""
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({"role": "user", "content": prompt})
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=settings.temperature,
                response_format={"type": "json_object"} if json_mode else None
            )
            return response.choices[0].message.content
        except Exception as e:
            raise Exception(f"OpenAI generation failed: {str(e)}")
    
    async def _generate_gemini(self, prompt: str, system_prompt: str = None, json_mode: bool = False) -> str:
        """Generate response using Gemini"""
        try:
            # Combine system prompt and user prompt for Gemini
            full_prompt = ""
            if system_prompt:
                full_prompt += f"System Instructions: {system_prompt}\n\n"
            
            full_prompt += f"User Request: {prompt}"
            
            if json_mode:
                full_prompt += "\n\nIMPORTANT: You MUST respond with valid JSON only. Do not include any other text, explanations, or markdown formatting. Just the JSON."
            
            response = self.model.generate_content(full_prompt)
            
            # Extract text from response
            if hasattr(response, 'text'):
                return response.text
            elif hasattr(response, 'candidates') and response.candidates:
                return response.candidates[0].content.parts[0].text
            else:
                raise Exception("No response text found in Gemini response")
                
        except Exception as e:
            raise Exception(f"Gemini generation failed: {str(e)}")
    
    async def generate_structured(self, prompt: str, system_prompt: str, output_schema: Dict[str, Any]) -> Dict[str, Any]:
        """Generate structured JSON response"""
        # Enhance system prompt for JSON output
        if self.provider == LLMProvider.GEMINI:
            json_schema_str = json.dumps(output_schema, indent=2)
            enhanced_system_prompt = f"{system_prompt}\n\nYou MUST output valid JSON that matches this schema:\n{json_schema_str}"
            response = await self.generate(prompt, enhanced_system_prompt, json_mode=True)
        else:
            schema_prompt = f"\n\nOutput must be valid JSON matching this schema: {json.dumps(output_schema)}"
            full_prompt = prompt + schema_prompt
            response = await self.generate(full_prompt, system_prompt, json_mode=True)
        
        # Clean and parse JSON response
        try:
            # Remove markdown code blocks if present
            import re
            json_match = re.search(r'```json\n(.*?)\n```', response, re.DOTALL)
            if json_match:
                response = json_match.group(1)
            
            # Try to parse JSON
            return json.loads(response)
        except json.JSONDecodeError as e:
            # Try to extract JSON from text
            try:
                # Find JSON-like content
                json_start = response.find('{')
                json_end = response.rfind('}') + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = response[json_start:json_end]
                    return json.loads(json_str)
            except:
                raise ValueError(f"Failed to parse JSON from response. Error: {e}\nResponse: {response}")