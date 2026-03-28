"""
Curriculum and subject constants used throughout the application.
"""

CURRICULA = {
    "NA_ELEM": {
        "label": "北美小学",
        "subjects": {
            "MATH": "数学"
        }
    },
    "NA_HS": {
        "label": "北美高中",
        "subjects": {
            "MATH": "数学",
            "PHYSICS": "物理",
            "CHEMISTRY": "化学"
        }
    },
    "IB": {
        "label": "IB",
        "subjects": {
            "MATH_AA": "数学 AA",
            "MATH_AI": "数学 AI",
            "PHYSICS": "物理",
            "CHEMISTRY": "化学"
        }
    },
    "AP": {
        "label": "AP",
        "subjects": {
            "CALC_AB": "微积分 AB",
            "CALC_BC": "微积分 BC",
            "PHYSICS_1": "物理 1",
            "PHYSICS_2": "物理 2",
            "PHYSICS_C_MECH": "物理 C 力学",
            "PHYSICS_C_EM": "物理 C 电磁",
            "STATISTICS": "统计学",
            "CHEMISTRY": "化学"
        }
    }
}

MATERIAL_TYPES = {
    "HANDOUT": "讲义",
    "WORKSHEET": "练习题",
    "TEST": "测试卷",
    "EXAM": "考试卷",
    "NOTES": "笔记",
    "FORMULA_SHEET": "公式表",
    "OTHER": "其他"
}

GRADE_LEVELS = {
    "NA_ELEM": ["K", "Grade 1", "Grade 2", "Grade 3", "Grade 4", "Grade 5", "Grade 6", "Grade 7", "Grade 8"],
    "NA_HS": ["Grade 9", "Grade 10", "Grade 11", "Grade 12"],
    "IB": ["Year 1 (Grade 11)", "Year 2 (Grade 12)"],
    "AP": ["Grade 11", "Grade 12"]
}

# Detailed prompts context for AI generation
CURRICULUM_CONTEXT = {
    "NA_ELEM": {
        "MATH": {
            "description": "North American Elementary School Mathematics (K-Grade 8)",
            "standards": "Common Core State Standards (CCSS) or provincial curriculum",
            "topics_by_grade": {
                "K-2": "Counting, number sense, basic addition/subtraction, shapes, measurement",
                "3-5": "Multiplication, division, fractions, decimals, area/perimeter, data",
                "6-8": "Ratios, proportions, integers, expressions, equations, geometry, statistics"
            }
        }
    },
    "NA_HS": {
        "MATH": {
            "description": "North American High School Mathematics (Grades 9-12)",
            "courses": "Pre-Algebra, Algebra I, Geometry, Algebra II, Pre-Calculus, Trigonometry",
            "standards": "Common Core or provincial curriculum"
        },
        "PHYSICS": {
            "description": "North American High School Physics",
            "topics": "Kinematics, dynamics, energy, waves, electricity, magnetism, optics, modern physics"
        },
        "CHEMISTRY": {
            "description": "North American High School Chemistry",
            "topics": "Atomic structure, periodic table, bonding, reactions, stoichiometry, thermochemistry, equilibrium, acids/bases, electrochemistry"
        }
    },
    "IB": {
        "MATH_AA": {
            "description": "IB Mathematics: Analysis and Approaches (AA) HL/SL",
            "topics": "Algebra, functions, trigonometry, calculus, statistics & probability, proof"
        },
        "MATH_AI": {
            "description": "IB Mathematics: Applications and Interpretation (AI) HL/SL",
            "topics": "Number/algebra, functions, geometry/trigonometry, statistics/probability, calculus"
        },
        "PHYSICS": {
            "description": "IB Physics HL/SL",
            "topics": "Measurement, mechanics, thermal physics, waves, electricity, magnetism, atomic physics, nuclear physics, energy production"
        },
        "CHEMISTRY": {
            "description": "IB Chemistry HL/SL",
            "topics": "Stoichiometry, atomic theory, periodicity, bonding, energetics, kinetics, equilibrium, acids/bases, oxidation/reduction, organic chemistry"
        }
    },
    "AP": {
        "CALC_AB": {
            "description": "AP Calculus AB",
            "topics": "Limits, derivatives, integrals, fundamental theorem of calculus, applications"
        },
        "CALC_BC": {
            "description": "AP Calculus BC",
            "topics": "All AB topics plus: series, parametric/polar/vector functions, advanced integration techniques"
        },
        "PHYSICS_1": {
            "description": "AP Physics 1: Algebra-Based",
            "topics": "Kinematics, dynamics, circular motion, energy, momentum, simple harmonic motion, waves, sound, circuits"
        },
        "PHYSICS_2": {
            "description": "AP Physics 2: Algebra-Based",
            "topics": "Fluids, thermodynamics, electric force/field/potential, circuits, magnetism, optics, modern physics"
        },
        "PHYSICS_C_MECH": {
            "description": "AP Physics C: Mechanics (Calculus-Based)",
            "topics": "Kinematics, Newton's laws, work/energy, systems, rotation, oscillations, gravitation"
        },
        "PHYSICS_C_EM": {
            "description": "AP Physics C: Electricity and Magnetism (Calculus-Based)",
            "topics": "Electrostatics, conductors, capacitors, circuits, magnetic fields, electromagnetic induction"
        },
        "STATISTICS": {
            "description": "AP Statistics",
            "topics": "Exploratory data analysis, sampling/experimentation, probability, statistical inference"
        },
        "CHEMISTRY": {
            "description": "AP Chemistry",
            "topics": "Atomic structure, molecular structure, intermolecular forces, chemical reactions, kinetics, thermodynamics, equilibrium, electrochemistry"
        }
    }
}
