import re
from typing import Optional, Tuple, List

class ContextAnalyzer:
    @staticmethod
    def extract_university_info(text: str) -> Tuple[Optional[str], Optional[int]]:
        """
        Extracts University Group (I, II, III, IV, V) and Score (0-700) from Azerbaijani text.
        """
        text_lower = text.lower()
        
        group = None
        score = None
        
        # Match groups like "1-ci", "1 ci", "I qrup", "qrup 1"
        group_map = {
            r'\b1-?(ci|ci)\b|\b1\s*qrup\b|\bI\s*qrup\b': 'I',
            r'\b2-?(ci|ci)\b|\b2\s*qrup\b|\bII\s*qrup\b': 'II',
            r'\b3-?(cü|cu)\b|\b3\s*qrup\b|\bIII\s*qrup\b': 'III',
            r'\b4-?(cü|cu)\b|\b4\s*qrup\b|\bIV\s*qrup\b': 'IV',
            r'\b5-?(ci|ci)\b|\b5\s*qrup\b|\bV\s*qrup\b': 'V'
        }
        
        for pattern, grp in group_map.items():
            if re.search(pattern, text_lower):
                group = grp
                break
                
        # Match score between 0 and 700. Example: "550 bal", "topladigim 600", "500"
        score_match = re.search(r'\b([1-6]?[0-9]{1,2}|700)\b(?:\s*bal)?', text_lower)
        if score_match:
            try:
                extracted_score = int(score_match.group(1))
                if 0 <= extracted_score <= 700:
                    score = extracted_score
            except ValueError:
                pass
                
        return group, score

    @staticmethod
    def resolve_shorthand(user_input: str, previous_options: List[str]) -> str:
        """
        Translates shorthand inputs (like "1", "2") to the actual full text option.
        """
        if not previous_options:
            return user_input
            
        user_input_clean = user_input.strip().lower()
        
        # Check if input is a number representing an index (1-based)
        if user_input_clean.isdigit():
            idx = int(user_input_clean) - 1
            if 0 <= idx < len(previous_options):
                return previous_options[idx]
                
        # Check partial text match
        for opt in previous_options:
            if user_input_clean in opt.lower():
                return opt
                
        return user_input
