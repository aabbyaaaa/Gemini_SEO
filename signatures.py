import dspy

# ==========================================
# Stage 1: FAQ 專用生成器 (Focus on Block 5)
# ==========================================
class GenerateFAQ(dspy.Signature):
    """
    為 FAQ 區塊 (Block 5) 生成具體的「How-to」、「為什麼」或「故障排除」類問題。
    
    【關鍵規則】：
    1. 語言：必須是繁體中文 (Traditional Chinese)。
    2. 品牌中立：絕對不要包含任何具體品牌名稱。
    3. 焦點：生成用戶在遇到問題或需要深度細節時會問的「長尾問題」(Long-tail)，避免生成「是什麼」這種定義型問題。
    """
    
    seeds = dspy.InputField(desc="關鍵字同義詞列表")
    category_type = dspy.InputField(desc="產品類別 ('Equipment' 儀器 或 'Consumable' 耗材)")
    
    # 產出 20 個潛在的 FAQ 問題
    faq_questions = dspy.OutputField(desc="包含 20 個具體問題的列表 (例如：'如何校正？', '為什麼會漏液？')")


# ==========================================
# Stage 3: 專業內容寫作 (The Content Writer)
# ==========================================
class WriteContent(dspy.Signature):
    """
    根據檢索到的真實資料 (Context) 與嚴格指令，撰寫 SEO 文章的特定區塊。
    
    【SEO & GEO 最高憲法 (必須遵守)】：
    1. **直接答案優先 (Direct Answer First)**：
       - 對於定義或問題，第一句話必須直接給出答案或結論 (符合 Google SGE/GEO 偏好)。不要鋪墊廢話。
       
    2. **對抗 AI 檢測 (Anti-AI Detection)**：
       - 嚴禁使用過度修飾的轉折詞，如「總之」、「綜上所述」、「值得注意的是」、「此外」、「總而言之」。
       - 使用「主觀/專家」口吻：例如「根據經驗」、「我們建議」、「實測發現」、「要注意的是」。
       - 句型長短交錯 (Burstiness)，模仿人類自然的寫作節奏，不要每句長度都一樣。
       
    3. **真實性與權威性 (E-E-A-T)**：
       - 內容必須基於 `retrieved_context` 提供的真實資料 (Tavily 搜尋結果)。
       - 如果資料中有 ISO 標準、實驗數據、具體法規，請務必引用，這能大幅增加信任度。
       
    4. **品牌安全 (Brand Safety)**：
       - 只能提及 `allowed_brands` 中的品牌。嚴禁提及競品名稱。
    """
    
    block_name = dspy.InputField(desc="區塊名稱 (Block Name)")
    assigned_queries = dspy.InputField(desc="分配給此區塊的搜尋關鍵字")
    
    # 👇 接收 Tavily 的真實資料 (RAG)
    retrieved_context = dspy.InputField(desc="來自 Tavily API 的即時搜尋結果。這是內容的「唯一真實來源」，請優先基於此內容撰寫。")
    
    specific_instructions = dspy.InputField(desc="該區塊專屬的寫作模板與排版指令 (來自 main.py)")
    category_type = dspy.InputField(desc="產品類別 ('Equipment' 儀器 或 'Consumable' 耗材)")
    allowed_brands = dspy.InputField(desc="允許提及的白名單品牌列表")
    
    content = dspy.OutputField(desc="生成的內容 (繁體中文，純文字，包含 SEO 優化與語意標記)")