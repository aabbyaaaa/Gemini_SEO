import dspy

# ==========================================
# Stage 1: FAQ 專用生成器 (Focus on Block 5)
# ==========================================
class GenerateFAQ(dspy.Signature):
    """
    Generate specific 'How-to', 'Why', and 'Troubleshooting' questions for the FAQ section (Block 5).
    
    CRITICAL RULES:
    1. Language: Traditional Chinese (繁體中文).
    2. Brand Neutral: NO specific brand names.
    3. Focus: Generate questions that users ask when they have problems or need deep details (Long-tail).
    """
    
    seeds = dspy.InputField(desc="List of synonym keywords.")
    category_type = dspy.InputField(desc="'Equipment' or 'Consumable'.")
    
    # 產出 20 個潛在的 FAQ 問題
    faq_questions = dspy.OutputField(desc="List of 20 specific questions (e.g., 'How to calibrate?', 'Why is it leaking?').")


# ==========================================
# Stage 3: 專業內容寫作 (The Content Writer)
# ==========================================
class WriteContent(dspy.Signature):
    """
    Write a specific section (Block) of an SEO article based on STRICT INSTRUCTIONS.
    
    GLOBAL RULES:
    1. Pure Text Only: NO Markdown (#, **), NO HTML.
    2. Embedded Numbering: Use "1. ... 2. ..." for lists.
    3. Brand Safety: MENTION ONLY BRANDS in 'allowed_brands'.
    """
    
    block_name = dspy.InputField(desc="Name of the block.")
    assigned_queries = dspy.InputField(desc="Search keywords for this block.")
    context_keywords = dspy.InputField(desc="Deep context (English terms).")
    
    # ⭐ 這是新的核心：接收固定的寫作模板指令
    specific_instructions = dspy.InputField(desc="The specific writing template/instructions for this block.")
    
    category_type = dspy.InputField(desc="'Equipment' or 'Consumable'.")
    allowed_brands = dspy.InputField(desc="Allowed brand list.")
    
    content = dspy.OutputField(desc="Generated content (Pure text).")


# ==========================================
# 工具: 英文擴充
# ==========================================
class ExtendToEnglish(dspy.Signature):
    """
    Translate Chinese keywords into professional English technical terms for deep research.
    """
    chinese_keywords = dspy.InputField(desc="List of Chinese keywords.")
    category_type = dspy.InputField(desc="Product category.")
    english_queries = dspy.OutputField(desc="List of 3-5 professional English search queries.")