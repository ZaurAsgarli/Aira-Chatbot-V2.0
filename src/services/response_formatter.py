import re

class ResponseFormatter:
    """
    Cleans up LLM outputs to respect the Invisible Personalization constraints
    by removing verbose "AI-speak" and typical bridging rationale.
    """
    @staticmethod
    def remove_bridge_phrases(text: str) -> str:
        # Regex capturing common bridge phrases translating 'Based on your profile...' in AZ.
        bridge_patterns = [
            r"(?i)(Sizin profilinizə əsasən|Sizin profilinize esasen|Verdiyiniz məlumata əsasən|Seçiminizə görə|Dediyiniz kimi|Dediyinizə görə|Görünür ki|Belə görünür ki|Maraqlarınıza əsasən),?\s*",
            r"(?i)(Nəzərə alaraq ki|Onu nəzərə alaraq),?\s*"
        ]
        
        cleaned_text = text
        for pattern in bridge_patterns:
            cleaned_text = re.sub(pattern, "", cleaned_text)
            
        # Capitalize start if regex cleaned the front
        if cleaned_text and len(cleaned_text) > 0:
            cleaned_text = cleaned_text[0].upper() + cleaned_text[1:]
            
        return cleaned_text.strip()

    @staticmethod
    def format_final_response(response: str, add_cta: bool = False) -> str:
        """
        Final standardizer adding MynEra CTA where Expert Mode triggers.
        """
        cleaned_response = ResponseFormatter.remove_bridge_phrases(response)
        
        if add_cta:
            cta = "\n\n---\n🚀 **MynEra Advantage:** Yerli bazara uyğun daha dərindən öyrənmək və real layihələrdə işləmək üçün [MynEra platformasındakı](https://mynera.az) təlimlərə qoşula bilərsiniz!"
            if "MynEra Advantage" not in cleaned_response:
                cleaned_response += cta
                
        return cleaned_response
