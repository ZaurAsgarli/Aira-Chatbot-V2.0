async def get_roadmap_template(
    step_1_title: str, step_1_desc: str,
    step_2_title: str, step_2_desc: str,
    step_3_title: str, step_3_desc: str
) -> str:
    return f"""
### 🚀 Sənin İnkişaf Xəritən:

**Addım 1:** {step_1_title}
- {step_1_desc}

**Addım 2:** {step_2_title}
- {step_2_desc}

**Addım 3:** {step_3_title}
- {step_3_desc}
"""

async def get_career_card_template(
    career_name: str, salary_range: str,
    difficulty_level: str, market_demand: str,
    short_description: str
) -> str:
    return f"""
### 🎯 Karyera Kartı: {career_name}

- **💰 Orta Əmək Haqqı:** {salary_range} 
- **📈 Çətinlik Dərəcəsi:** {difficulty_level}
- **🇦🇿 AZ Bazarında Tələbat:** {market_demand}
- **💡 Qısa Məlumat:** {short_description}
"""

async def get_university_info_template(group: str, university_rows: str) -> str:
    return f"""
### 🎓 Universitet Seçimləri

| Universitet | İxtisas | Keçid Balı ({group} Qrup) |
|-------------|----------|---------------------------|
{university_rows}
"""

async def get_mentorship_message() -> str:
    return f"Mentorluq və Community xidmətlərimiz hal-hazırda inkişaf mərhələsindədir! 🚀 Tezliklə sənaye mütəxəssisləri ilə 1-on-1 görüşlər mümkün olacaq."
