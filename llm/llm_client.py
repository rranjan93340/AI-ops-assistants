import json
import logging
from typing import Dict, Any, Optional
import openai
import google.generativeai as genai
from tenacity import retry, stop_after_attempt, wait_exponential
from config.settings import settings, LLMProvider

logger = logging.getLogger(__name__)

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
        """Generate structured response with multiple attempts"""
        max_attempts = 3
        last_error = None
        
        for attempt in range(max_attempts):
            try:
                logger.info(f"Attempt {attempt + 1}/{max_attempts} to generate structured response")
                
                # Simplify the prompt for later attempts
                if attempt > 0:
                    simplified_prompt = f"Task: {prompt}\n\nProvide JSON with steps array. Each step: id, description, tool (github/weather), parameters."
                    return await self.generate_structured(
                        prompt=simplified_prompt,
                        system_prompt="Output JSON only. No explanations.",
                        output_schema=output_schema
                    )
                
                return await self.generate_structured(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    output_schema=output_schema
                )
                
            except Exception as e:
                last_error = e
                logger.warning(f"Attempt {attempt + 1} failed: {str(e)}")
                import asyncio
                await asyncio.sleep(1)  # Wait before retry
        
        raise Exception(f"All {max_attempts} attempts failed. Last error: {last_error}")