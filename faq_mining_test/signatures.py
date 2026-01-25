import dspy

# ==========================================
# 模組 1: 社群挖掘 (Mining) - 加入去品牌化與多元性
# ==========================================
class MineRealQuestions(dspy.Signature):
    """
    Analyze raw content from Forums, Manufacturer FAQs, and Guides.
    Extract distinct, high-value user questions.
    
    CRITICAL RULES:
    1. Output Language: Traditional Chinese (繁體中文).
    2. **De-branding**: If a question mentions a specific brand (e.g., "Eppendorf", "Gilson"), rewrite it to be generic (e.g., "Micropipette").
    3. **Diversity**: Look for questions in these categories:
       - Usage Tips (技巧)
       - Maintenance (保養)
       - Compatibility (相容性)
       - Troubleshooting (故障)
       - Common Myths (迷思)
    4. IGNORE: Simple definitions ("What is it?") or "Where to buy".
    5. Format: Return a Python list of 5-8 specific questions.
    """
    
    raw_content = dspy.InputField(desc="Raw text from search results.")
    category_type = dspy.InputField(desc="Product category.")
    
    real_user_questions = dspy.OutputField(desc="List of extracted generic questions.")

# ==========================================
# 模組 2: 保底生成 (Fallback) - 7~10 個多元問題
# ==========================================
class GenerateFallbackFAQ(dspy.Signature):
    """
    Act as a Senior Lab Manager. Since we couldn't find enough online questions, 
    generate 10 high-quality FAQ questions based on your expertise for this product type.
    
    CRITICAL RULES:
    1. Language: Traditional Chinese (繁體中文).
    2. **Diversity is Key**: You MUST generate questions covering:
       - 2x Operational Mistakes (常見操作錯誤)
       - 2x Maintenance & Care (保養與壽命)
       - 2x Selection/Comparison (規格選擇與比較)
       - 2x Application Scenarios (特殊應用場景)
       - 2x Troubleshooting (故障排除)
    3. NO "What is [Product]?" questions.
    4. NO Brand names.
    """
    
    english_seed = dspy.InputField(desc="Product English Name (e.g., Micropipette).")
    category_type = dspy.InputField(desc="Product Category.")
    
    fallback_questions = dspy.OutputField(desc="List of 10 diverse, high-value questions.")

# ==========================================
# 模組 3: 專業解答 (Answering) - 翻譯三明治策略
# ==========================================
class WriteFAQAnswer(dspy.Signature):
    """
    Write a professional answer for a specific user question based on retrieved technical context.
    
    RULES:
    1. Language: Traditional Chinese (繁體中文).
    2. Format: Pure text, NO Markdown.
    3. **Generalization**: If the context describes a specific brand's fix, generalize it to apply to most standard equipment.
    4. Tone: Helpful expert.
    5. Length: 100-150 words.
    """
    
    question = dspy.InputField(desc="User question.")
    retrieved_context = dspy.InputField(desc="Technical context (English solutions).")
    
    answer = dspy.OutputField(desc="Generated answer.")