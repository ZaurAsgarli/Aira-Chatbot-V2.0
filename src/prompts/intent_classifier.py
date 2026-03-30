import re

async def classify_intent(user_input: str, current_tree_state: str = None) -> str:
    """
    İstifadəçinin daxil etdiyi mətni (intent) təhlil edərək lazımi rejimə yönləndirir.
    Asinxron (async) olaraq çalışır və bloklama əməliyyatlarından qaçınır.
    """
    user_input_lower = user_input.lower()
    
    mentor_keywords = ["mentor", "community", "ekspertlə danış", "köməkçi tap", "canlı", "mentorship", "ekspertə qoşul", "bələdçi"]
    university_keywords = ["universitet", "bal", "ixtisas", "dim", "qəbul", "akademiya", "tqdk", "kodu"]
    specific_keywords = ["maaş", "roadmap", "hansı dil", "necə öyrənim", "əsas", "tələb", "vakansiya", "yol xəritəsi", "əmək haqqı"]
    
    # 1. Mentor Qərəzi (Intent)
    if any(bool(re.search(r'\b' + kw + r'\b', user_input_lower)) for kw in mentor_keywords):
        return "MENTOR_QUERY"
        
    # 2. Universitet Sorğusu
    if any(bool(re.search(r'\b' + kw + r'\b', user_input_lower)) for kw in university_keywords):
        return "SPECIFIC_QUERY_UNIVERSITY"
    
    # 3. Spesifik Karyera Məlumatı
    if any(bool(re.search(r'\b' + kw + r'\b', user_input_lower)) for kw in specific_keywords):
        return "SPECIFIC_QUERY_CAREER"
        
    # 4. Binary Tree (Qərar Ağacı) İzləməsi
    if current_tree_state == "root" or current_tree_state is None:
        return "STARTING"
    else:
        return "ANSWERING"
