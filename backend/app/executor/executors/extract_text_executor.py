from .base_executor import BaseExecutor
from typing import Dict, Any
from bs4 import BeautifulSoup

class ExtractTextExecutor(BaseExecutor):
    """Extract text from HTML using CSS selector"""
    
    async def execute(self, environment, node_data: Dict[str, Any]) -> bool:
        try:
            html_content = environment.get_input("Html")
            selector = environment.get_input("Selector")
            
            # Debug logging to see what inputs we have
            all_inputs = environment.environment.phases.get(environment.node_id, {}).get("inputs", {})
            environment.log.info(f"All available inputs: {list(all_inputs.keys())}")
            environment.log.info(f"Html input: {'Found' if html_content else 'Missing'}")
            environment.log.info(f"Selector input: {'Found' if selector else 'Missing'}")
            
            if not html_content:
                environment.log.error("HTML content is required")
                return False
                
            if not selector:
                environment.log.error("Selector is required")
                return False
            
            environment.log.info(f"Extracting text using selector: {selector}")
            
            # Parse HTML
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Find elements using CSS selector
            elements = soup.select(selector)

            
            if not elements:
                environment.log.error(f"No elements found with selector: {selector}")
                return False
            
            # Extract text from first matching element
            extracted_text = elements[0].get_text(strip=True)
            
            # Set output
            environment.set_output("Extracted text", extracted_text)
            environment.log.info(f"Extracted text: {extracted_text[:100]}...")
            
            return True
            
        except Exception as e:
            environment.log.error(f"Failed to extract text: {str(e)}")
            return False