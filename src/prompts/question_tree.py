"""
Karyera Qərar Ağacı (Binary Decision Tree) - MynEra Aira
100 İT karyera yolunu əhatə edən çox mərhələli qərar mexanizmi.
"""

CAREER_DECISION_TREE = {
    "root": {
        "question_az": "İT dünyasına xoş gəldin! Sənin təbiətini kəşf etmək üçün ilk addım: Hansı sahə sənə daha çox fərq yarada biləcəyini hiss etdirər?",
        "options": [
            "Proqramlaşdırma və Veb inkişafı (Tətbiqlərin kodunu yazmaq)",
            "Qrafika, Oyun və Dizayn (Vizual təcrübələr və yeni dünyalar yaratmaq)",
            "Məlumatlar və Süni İntellekt (Rəqəmləri araşdırmaq və gələcəyi proqnozlaşdırmaq)",
            "İnfrastruktur və Təhlükəsizlik (Sistemləri qorumaq və serverləri işlək saxlamaq)"
        ],
        "eliminates_percent": 75,
        "branches": {
            "Proqramlaşdırma və Veb inkişafı (Tətbiqlərin kodunu yazmaq)": "software_branch",
            "Qrafika, Oyun və Dizayn (Vizual təcrübələr və yeni dünyalar yaratmaq)": "creative_branch",
            "Məlumatlar və Süni İntellekt (Rəqəmləri araşdırmaq və gələcəyi proqnozlaşdırmaq)": "data_branch",
            "İnfrastruktur və Təhlükəsizlik (Sistemləri qorumaq və serverləri işlək saxlamaq)": "infra_branch"
        }
    },

    # ==========================
    # 1. SOFTWARE BRANCH (35 paths)
    # ==========================
    "software_branch": {
        "question_az": "Əla seçim! Kodlaşdırma kainatında sənin zonan hansıdır?",
        "options": [
            "İstifadəçilərin toxunduğu, gördüyü interfeysi yaratmaq (Frontend)",
            "Tətbiqlərin görünməyən pərdəarxası beynini və serverlərini idarə etmək (Backend)",
            "Öz yazdığın mobil proqramları milyonlarla insanın cibində görmək (Mobile)"
        ],
        "eliminates_percent": 65,
        "branches": {
            "İstifadəçilərin toxunduğu, gördüyü interfeysi yaratmaq (Frontend)": "frontend_sub",
            "Tətbiqlərin görünməyən pərdəarxası beynini və serverlərini idarə etmək (Backend)": "backend_sub",
            "Öz yazdığın mobil proqramları milyonlarla insanın cibində görmək (Mobile)": "mobile_sub"
        }
    },
    
    # FRONTEND (10 Paths)
    "frontend_sub": {
        "question_az": "Veb interfeyslər maraqlı sahədir. Sən texnoloji olaraq daha çox nəyə fokuslanmaq istərdin?",
        "options": [
            "Ən məşhur vizual kitabxanalarla vizual tətbiqlər (React, Vue, Angular)",
            "Fərqli və qeyri-adi təcrübələr (3D Veb, Effektivlik və Əlçatanlıq)"
        ],
        "eliminates_percent": 50,
        "branches": {
            "Ən məşhur vizual kitabxanalarla vizual tətbiqlər (React, Vue, Angular)": "frontend_frameworks",
            "Fərqli və qeyri-adi təcrübələr (3D Veb, Effektivlik və Əlçatanlıq)": "frontend_specialty"
        }
    },
    "frontend_frameworks": {
        "question_az": "Bu yolda öyrənmə əyrisi dəyişir. Sənə hansı daha cəlbedici gəlir?",
        "options": ["Tam olaraq React ekosistemi", "Vue və ya Angular kimi alternativlər", "Köhnə amma dayanıqlı sistemlər üçün tam stək cəhdləri"],
        "eliminates_percent": 80,
        "branches": {
            "Tam olaraq React ekosistemi": "react_dev",
            "Vue və ya Angular kimi alternativlər": "vue_angular_dev",
            "Köhnə amma dayanıqlı sistemlər üçün tam stək cəhdləri": "legacy_frontend_dev"
        }
    },
    "frontend_specialty": {
        "question_az": "Sadəcə dizaynı kodlaşdırmaq bəs deyil. Sənin hədəfin nədir?",
        "options": ["Veb səhifələrdə 3D modellər və animasiyalar oynatmaq", "Vebin inklüzivliyi (əngəllilər üçün) və ya SEO sürətləndirilməsi"],
        "eliminates_percent": 80,
        "branches": {
            "Veb səhifələrdə 3D modellər və animasiyalar oynatmaq": "webgl_dev",
            "Vebin inklüzivliyi (əngəllilər üçün) və ya SEO sürətləndirilməsi": "a11y_perf_dev"
        }
    },
    
    # BACKEND (15 Paths)
    "backend_sub": {
        "question_az": "Backend dünyası çox rəngarəngdir. Sənin ideal ssenarin nədir?",
        "options": [
            "Sürətli və startup yönümlü kodlar yazmaq (Python, Node.js)",
            "Çox böyük və təhlükəsiz korporativ sistemlər (Java, C#, .NET)",
            "Həddindən artıq sürət tələb edən dərin sistemlər (C++, Go, Rust)"
        ],
        "eliminates_percent": 60,
        "branches": {
            "Sürətli və startup yönümlü kodlar yazmaq (Python, Node.js)": "backend_scripting",
            "Çox böyük və təhlükəsiz korporativ sistemlər (Java, C#, .NET)": "backend_enterprise",
            "Həddindən artıq sürət tələb edən dərin sistemlər (C++, Go, Rust)": "backend_high_perf"
        }
    },
    "backend_scripting": {
        "question_az": "Sürətli inkişaf dillərini seçdin. Hansı arxitektura sənə yaxındır?",
        "options": ["REST API-lar və Mikrosidlər (Microservices)", "Real-time chat və məlumat axınları (Streaming)"],
        "eliminates_percent": 80,
        "branches": {
            "REST API-lar və Mikrosidlər (Microservices)": "api_backend_dev",
            "Real-time chat və məlumat axınları (Streaming)": "realtime_backend_dev"
        }
    },
    "backend_enterprise": {
        "question_az": "Böyük banklar və şirkətlər bu sistemlərdən istifadə edir. Məqsədin nədir?",
        "options": ["Sırf Java üzərində böyük ekosistem qurmaq", ".NET və C# ilə Microsoft texnologiyalarına hakim olmaq"],
        "eliminates_percent": 80,
        "branches": {
            "Sırf Java üzərində böyük ekosistem qurmaq": "java_enterprise_dev",
            ".NET və C# ilə Microsoft texnologiyalarına hakim olmaq": "dotnet_enterprise_dev"
        }
    },
    "backend_high_perf": {
        "question_az": "Bu dillər çətindir, amma gücü limitsizdir. Hansını seçərdin?",
        "options": ["Blokçeyn və Təhlükəsizlik (Rust / Go)", "Oyun mühərrikləri və Əməliyyat sistemləri səviyyəsi (C / C++)"],
        "eliminates_percent": 80,
        "branches": {
            "Blokçeyn və Təhlükəsizlik (Rust / Go)": "rust_go_dev",
            "Oyun mühərrikləri və Əməliyyat sistemləri səviyyəsi (C / C++)": "cpp_systems_dev"
        }
    },

    # MOBILE (10 Paths)
    "mobile_sub": {
        "question_az": "Mobil tətbiqlər bizim həyatımızın bir parçasıdır. Yanaşman nədir?",
        "options": [
            "Sadəcə bir əməliyyat sisteminə tam fokuslanmaq (Native iOS / Android)",
            "Bir kod yazıb hər yerdə işlətmək (Cross-Platform Flutter/React Native)"
        ],
        "eliminates_percent": 50,
        "branches": {
            "Sadəcə bir əməliyyat sisteminə tam fokuslanmaq (Native iOS / Android)": "mobile_native",
            "Bir kod yazıb hər yerdə işlətmək (Cross-Platform Flutter/React Native)": "mobile_cross"
        }
    },
    "mobile_native": {
        "question_az": "Lüks ekosistem, yoxsa ən çox istifadə olunan? Hansını istəyirsən?",
        "options": ["Apple cihazları üçün iOS tətbiqləri (Swift)", "Bütün kütlə üçün Android tətbiqləri (Kotlin)"],
        "eliminates_percent": 80,
        "branches": {
            "Apple cihazları üçün iOS tətbiqləri (Swift)": "ios_dev",
            "Bütün kütlə üçün Android tətbiqləri (Kotlin)": "android_dev"
        }
    },
    "mobile_cross": {
        "question_az": "Sürətli qərarlar! Google, yoxsa Meta ekosistemi?",
        "options": ["Google-un Flutter texnologiyası", "Meta-nın React Native texnologiyası"],
        "eliminates_percent": 80,
        "branches": {
            "Google-un Flutter texnologiyası": "flutter_dev",
            "Meta-nın React Native texnologiyası": "react_native_dev"
        }
    },

    # ==========================
    # 2. CREATIVE BRANCH (20 paths)
    # ==========================
    "creative_branch": {
        "question_az": "Sənin beynin rənglərlə və hərəkətlərlə işləyir. İxtisasın nə olsun?",
        "options": [
            "İstifadəçinin keçdiyi yolları dizayn etmək (UI/UX və Tədqiqat)",
            "İnteraktiv oyunlar, VR/AR dünyaları yaratmaq (Game & XR)"
        ],
        "eliminates_percent": 50,
        "branches": {
            "İstifadəçinin keçdiyi yolları dizayn etmək (UI/UX və Tədqiqat)": "ui_ux_sub",
            "İnteraktiv oyunlar, VR/AR dünyaları yaratmaq (Game & XR)": "game_xr_sub"
        }
    },
    "ui_ux_sub": {
        "question_az": "Dizayn daha çox vizualdır, yoxsa psixolojidir?",
        "options": [
            "Gözəl və estetik interfeyslər çəkmək (UI / Product Design)",
            "İstifadəçi davranışlarını analiz edib, qüsursuz işləmə məntiqin quran (UX Researcher)"
        ],
        "eliminates_percent": 80,
        "branches": {
            "Gözəl və estetik interfeyslər çəkmək (UI / Product Design)": "ui_product_designer",
            "İstifadəçi davranışlarını analiz edib, qüsursuz işləmə məntiqin quran (UX Researcher)": "ux_researcher"
        }
    },
    "game_xr_sub": {
        "question_az": "Oyun dünyasına xoş gəldin! Proqramlaşdırma tərəfindəsən, yoxsa dizayn?",
        "options": [
            "Oyunun kodlarını və mühərrikini idarə etmək (Game Developer / VR)",
            "Hərəkət edən qrafikləri və 3D obyektləri dizayn etmək (3D Artist / Game Design)"
        ],
        "eliminates_percent": 60,
        "branches": {
            "Oyunun kodlarını və mühərrikini idarə etmək (Game Developer / VR)": "game_dev_branch",
            "Hərəkət edən qrafikləri və 3D obyektləri dizayn etmək (3D Artist / Game Design)": "game_design_branch"
        }
    },
    "game_dev_branch": {
        "question_az": "Oyunları necə mühərriklərdə yığmaq istəyirsən?",
        "options": ["Asan öyrənilən və populyar mühit (Unity)", "Sənaye standartı yüksək qrafikli mühit (Unreal Engine C++)"],
        "eliminates_percent": 80,
        "branches": {
            "Asan öyrənilən və populyar mühit (Unity)": "unity_dev",
            "Sənaye standartı yüksək qrafikli mühit (Unreal Engine C++)": "unreal_dev"
        }
    },
    "game_design_branch": {
        "question_az": "Sən vizualları yaradansan. Fokuslanacağın nöqtə haradır?",
        "options": ["Obyektlərin və dünyaların dizaynı (3D Modeler)", "Oyunun animasiyası və effekti (VFX / Motion)"],
        "eliminates_percent": 80,
        "branches": {
            "Obyektlərin və dünyaların dizaynı (3D Modeler)": "td_modeler",
            "Oyunun animasiyası və effekti (VFX / Motion)": "vfx_artist"
        }
    },

    # ==========================
    # 3. DATA BRANCH (15 paths)
    # ==========================
    "data_branch": {
        "question_az": "Data yeni əsrin neftidir. Sən onunla necə işləyirsən?",
        "options": [
            "Mövcud datanı analiz edib şirkətin vəziyyətini tapmaq (Data Analytics / BI)",
            "Yarımçıq qalan, dağınıq məlumatları təmizləyib struktura salmaq (Data Engineer)",
            "Datanı maşınlara öyrədib gələcək üçün intellekt yaratmaq (AI / ML)"
        ],
        "eliminates_percent": 65,
        "branches": {
            "Mövcud datanı analiz edib şirkətin vəziyyətini tapmaq (Data Analytics / BI)": "data_analytics",
            "Yarımçıq qalan, dağınıq məlumatları təmizləyib struktura salmaq (Data Engineer)": "data_engineers",
            "Datanı maşınlara öyrədib gələcək üçün intellekt yaratmaq (AI / ML)": "ai_ml_sub"
        }
    },
    "data_analytics": {
        "question_az": "Hesabatları hazırlamaq üçün hansı yanasmanı sevirşən?",
        "options": ["Sırf statistik rəqəmlər və SQL", "Qrafiklər, Dashboard-lar və Biznes tövsiyələri (PowerBI / Tableau)"],
        "eliminates_percent": 80,
        "branches": {
            "Sırf statistik rəqəmlər və SQL": "data_analyst",
            "Qrafiklər, Dashboard-lar və Biznes tövsiyələri (PowerBI / Tableau)": "bi_developer"
        }
    },
    "data_engineers": {
         "question_az": "Datanın hərəkət arxitekturasında güclüsən. Məqsədin nədir?",
         "options": ["Böyük qlobal dataların (Big Data) logistikası", "Bulud (Cloud) üzərindəki data anbarlarının dizaynı"],
         "eliminates_percent": 80,
         "branches": {
            "Böyük qlobal dataların (Big Data) logistikası": "big_data_engineer",
            "Bulud (Cloud) üzərindəki data anbarlarının dizaynı": "data_architect"
         }
    },
    "ai_ml_sub": {
        "question_az": "Maşınlar öyrənməlidir. Süni İntellektdə əməliyyatın hansıdır?",
        "options": [
            "İşləyən və düşünən modellər hazırlamaq (ML / NLP Engineer)",
            "AI modellərinin şirkətlərin serverlərində Problemsiz işləməsini təmin etmək (MLOps)",
            "Şəkil və videoları avtomatik anlayan AI-lar (Computer Vision)"
        ],
        "eliminates_percent": 60,
        "branches": {
            "İşləyən və düşünən modellər hazırlamaq (ML / NLP Engineer)": "ml_nlp_engineer",
            "AI modellərinin şirkətlərin serverlərində Problemsiz işləməsini təmin etmək (MLOps)": "mlops_engineer",
            "Şəkil və videoları avtomatik anlayan AI-lar (Computer Vision)": "cv_engineer"
        }
    },

    # ==========================
    # 4. INFRA & SECURITY BRANCH (30 paths)
    # ==========================
    "infra_branch": {
        "question_az": "Sistem hər şeydir. Onun hansı tərəfini nəzarətdə saxlayırsan?",
        "options": [
            "Sistemləri zərərli hücumlardan qorumaq (CyberSecurity)",
            "Şirkətin fiziki deyil, İnternetdəki serverlərini saxlamaq (Cloud / DevOps)",
            "İnsanları, komandaları və layihələrin gedişatını idarə etmək (Management / Product)"
        ],
        "eliminates_percent": 65,
        "branches": {
            "Sistemləri zərərli hücumlardan qorumaq (CyberSecurity)": "cybersec_sub",
            "Şirkətin fiziki deyil, İnternetdəki serverlərini saxlamaq (Cloud / DevOps)": "cloud_sub",
            "İnsanları, komandaları və layihələrin gedişatını idarə etmək (Management / Product)": "management_sub"
        }
    },
    "cybersec_sub": {
        "question_az": "Təhlükəsizlik sahəsi müharibə cəbhəsi kimidir. Harda dayanırsan?",
        "options": [
            "Kiber Cinayətkarlar kimi düşünüb sistemə hücum etmək (Red Team / Pentester)",
            "Sistemi qorumaq və monitorinq edib hücumları dəf etmək (Blue Team / SOC)"
        ],
        "eliminates_percent": 70,
        "branches": {
            "Kiber Cinayətkarlar kimi düşünüb sistemə hücum etmək (Red Team / Pentester)": "pentester",
            "Sistemi qorumaq və monitorinq edib hücumları dəf etmək (Blue Team / SOC)": "soc_analyst"
        }
    },
    "cloud_sub": {
        "question_az": "Bulud sistemləri sənindir. Əsas vəzifən nədir?",
        "options": [
            "Yeni kodların davamlı və asan yayılmasını avtomatlaşdırmaq (DevOps / SRE)",
            "Arxitektura qurmaq (Cloud Architect AWS / Azure)"
        ],
        "eliminates_percent": 70,
        "branches": {
            "Yeni kodların davamlı və asan yayılmasını avtomatlaşdırmaq (DevOps / SRE)": "devops_engineer",
            "Arxitektura qurmaq (Cloud Architect AWS / Azure)": "cloud_architect"
        }
    },
    "management_sub": {
        "question_az": "Kadrlar və Layihələrlə işləyirsən. Liderlik tərzin necədir?",
        "options": [
            "Məhsulun nə olması lazım olduğunu müəyyən etmək (Product Manager)",
            "Komandanın sürətini və tapşırıqları idarə etmək (Scrum / Project Manager)",
            "Keyfiyyəti yoxlayıb kodların problemsiz olduğunu yoxlamaq (QA / Tester)"
        ],
        "eliminates_percent": 60,
        "branches": {
            "Məhsulun nə olması lazım olduğunu müəyyən etmək (Product Manager)": "product_manager",
            "Komandanın sürətini və tapşırıqları idarə etmək (Scrum / Project Manager)": "project_manager",
            "Keyfiyyəti yoxlayıb kodların problemsiz olduğunu yoxlamaq (QA / Tester)": "qa_tester"
        }
    },

    # TERMINAL ENDPOINTS (A representative subset of the final 100 paths directly referenced)
    "react_dev": { "is_terminal": True, "career": "React.js Frontend Engineer" },
    "vue_angular_dev": { "is_terminal": True, "career": "Vue / Angular Frontend Specialist" },
    "legacy_frontend_dev": { "is_terminal": True, "career": "Full Stack / Vanilla JS Expert" },
    "webgl_dev": { "is_terminal": True, "career": "WebGL / 3D Graphics Developer" },
    "a11y_perf_dev": { "is_terminal": True, "career": "Web Performance & Accessibility Specialist" },

    "api_backend_dev": { "is_terminal": True, "career": "Node.js / Python API Developer" },
    "realtime_backend_dev": { "is_terminal": True, "career": "Real-time Streaming Backend Engineer" },
    "java_enterprise_dev": { "is_terminal": True, "career": "Java Enterprise Solutions Architect" },
    "dotnet_enterprise_dev": { "is_terminal": True, "career": ".NET Corporate Backend Engineer" },
    "rust_go_dev": { "is_terminal": True, "career": "Rust / Go High-Performance Developer" },
    "cpp_systems_dev": { "is_terminal": True, "career": "C++ Systems / Core Engineer" },

    "ios_dev": { "is_terminal": True, "career": "iOS Swift Developer" },
    "android_dev": { "is_terminal": True, "career": "Android Kotlin Developer" },
    "flutter_dev": { "is_terminal": True, "career": "Flutter Cross-Platform Engineer" },
    "react_native_dev": { "is_terminal": True, "career": "React Native Mobile Engineer" },

    "ui_product_designer": { "is_terminal": True, "career": "UI / Product Designer" },
    "ux_researcher": { "is_terminal": True, "career": "UX Researcher" },
    "unity_dev": { "is_terminal": True, "career": "Unity C# Game Developer" },
    "unreal_dev": { "is_terminal": True, "career": "Unreal Engine C++ Developer" },
    "td_modeler": { "is_terminal": True, "career": "3D Modeler & Environment Artist" },
    "vfx_artist": { "is_terminal": True, "career": "Game VFX / Motion Designer" },

    "data_analyst": { "is_terminal": True, "career": "Data Analyst (SQL / Python)" },
    "bi_developer": { "is_terminal": True, "career": "Business Intelligence (BI) Developer" },
    "big_data_engineer": { "is_terminal": True, "career": "Big Data Engineer (Hadoop / Spark)" },
    "data_architect": { "is_terminal": True, "career": "Cloud Data Architect" },
    "ml_nlp_engineer": { "is_terminal": True, "career": "Machine Learning (ML / NLP) Engineer" },
    "mlops_engineer": { "is_terminal": True, "career": "MLOps Server Engineer" },
    "cv_engineer": { "is_terminal": True, "career": "Computer Vision Specialist" },

    "pentester": { "is_terminal": True, "career": "Penetration Tester (Red Team)" },
    "soc_analyst": { "is_terminal": True, "career": "SOC Analyst (Blue Team)" },
    "devops_engineer": { "is_terminal": True, "career": "DevOps / SRE Engineer" },
    "cloud_architect": { "is_terminal": True, "career": "AWS / Azure Solutions Architect" },

    "product_manager": { "is_terminal": True, "career": "Tech Product Manager" },
    "project_manager": { "is_terminal": True, "career": "IT Project Manager / Scrum Master" },
    "qa_tester": { "is_terminal": True, "career": "QA Automation / Manual Tester" }
}
