import dspy
import os
import json
import ast
import re
from dotenv import load_dotenv

from signatures import GenerateFAQ, WriteContent
import validator
from tavily_client import get_tavily_extract_context

# 1. 環境設定
load_dotenv()
openai_api_key = os.getenv("OPENAI_API_KEY")
serpapi_key = os.getenv("SERPAPI_KEY")
tavily_api_key = os.getenv("TAVILY_API_KEY")

if not openai_api_key or not serpapi_key or not tavily_api_key:
    raise ValueError("❌ 請檢查 .env 設定 (需包含 OPENAI, SERPAPI, TAVILY)。")

lm = dspy.LM('openai/gpt-4o', api_key=openai_api_key)
dspy.configure(lm=lm)

# ==========================================
# 🧠 核心知識庫：固定模板與搜尋公式
# ==========================================

def get_fixed_query_plan(seed, category_type):
    # 搜尋詞保持不變，因為這些詞很通用
    s = seed.split()[0] 
    if category_type == "Equipment":
        return {
            "block_0_snippet": [f"{s} 是什麼", f"{s} 定義"],
            "block_1_definition": [f"{s} 特點", f"{s} 功能", f"{s} 規格"],
            "block_2_application": [f"{s} 應用", f"{s} 實驗室 用途"],
            "block_3_selection": [f"{s} 選購 指南", f"{s} 規格 選擇"],
            "block_4_usage": [f"{s} SOP", f"{s} 校正", f"{s} 保養"]
        }
    else: 
        return {
            "block_0_snippet": [f"{s} 是什麼", f"{s} 用途"],
            "block_1_definition": [f"{s} 材質", f"{s} 規格", f"{s} 特點"],
            "block_2_application": [f"{s} 適用 實驗", f"{s} 樣本 保存"],
            "block_3_selection": [f"{s} 選購", f"{s} 挑選"],
            "block_4_usage": [f"{s} 使用 方法", f"{s} 滅菌"]
        }

def get_writing_instructions(category_type, allowed_brands, product_types):
    """
    V5.4: 解放內容限制，強化 RAG 靈活度。
    """
    
    common_rules = """
    【最高指導原則 (排版與語氣)】：
    1. 必須使用繁體中文 (Traditional Chinese)。
    2. **嚴禁使用 Markdown 語法** (如 **粗體**、# 標題、- 列表)。
    3. **嚴禁使用 HTML 標籤** (如 <h3>, <b>)。
    4. 僅允許使用純文字編號 (如 1. 2. 3.) 或 【括號標題】。
    5. 語氣模仿「資深實驗室人員」，專業、客觀、解決問題導向。
    6. **RAG 核心**：內容必須基於 `retrieved_context` (真實資料)，不要自己瞎掰，也不要受限於模板的預設主題。
    """

    if category_type == "Equipment":
        return {
            "block_0_snippet": f"""
            {common_rules}
            【內容重點】：
            請針對關鍵字撰寫一段 80~100 字的精準定義。
            1. 第一句話：直接定義它是什麼 (Direct Answer)，並說明核心功能。
            2. 第二句話：說明其在科學實驗中的重要性。
            3. 【品牌置入】：最後請參考以下資訊，寫一句客觀的市場觀察（請根據句意靈活變化，不要死板套用）：
               - 推薦品牌：{allowed_brands}
               - 涵蓋規格：{product_types}
               範例語氣：「市面上如 {allowed_brands.split(',')[0]} 等品牌，提供從 {product_types.split('、')[0]} 到高階款的多樣選擇，是實驗室的可靠夥伴。」(請發揮創意改寫，不要抄範例)。
            """,
            
            "block_1_definition": f"""
            {common_rules}
            【禁止事項】：絕對禁止出現任何具體品牌名稱。
            
            【寫作指令 - 萃取特點】：
            請閱讀檢索到的真實資料，歸納出該產品 **最核心的 3 個技術特點 (Key Features)**。
            
            【排版格式】：
            請使用純文字編號 (1. 2. 3.)，格式如下：
            1. [特點名稱]：[詳細說明內容...]
            2. [特點名稱]：[詳細說明內容...]
            3. [特點名稱]：[詳細說明內容...]
            
            (注意：特點名稱請根據資料自訂，例如「PID溫控」、「氣密性設計」等，不要瞎掰。)
            """,
            
            "block_2_application": f"""
            {common_rules}
            【禁止事項】：絕對禁止出現任何具體品牌名稱。
            【排版規則】：
            1. **嚴禁前言與結語** (不要寫「以下是應用場景...」)。
            2. 直接列出 3~5 個場景。
            
            【寫作指令】：
            請閱讀檢索資料，找出該設備最常被使用的 3~5 個具體實驗場景。
            
            【排版格式】：
            1. [場景名稱]：說明在該實驗中，為何需要此設備的穩定性/精確度。
            2. [場景名稱]：說明...
            """,
            
            "block_3_selection": f"""
            {common_rules}
            【禁止事項】：絕對禁止出現任何具體品牌名稱。
            【排版規則】：嚴禁前言、結語、品牌推薦。
            
            【寫作指令】：
            請閱讀檢索到的「選購指南」或「規格表」，歸納出用戶在購買此設備時，最應該考慮的 3 個關鍵因素。
            
            【排版格式】：
            1. [考量點名稱]：(例如：腔體容量、溫控範圍、最高轉速...請根據產品自訂)。
               內容：引導讀者如何根據實驗需求來選擇適合的規格。
            2. [考量點名稱]：...
            3. [考量點名稱]：...
            """,
            
            "block_4_usage": f"""
            {common_rules}
            【禁止事項】：絕對禁止出現任何具體品牌名稱。
            【排版規則】：
            1. 嚴禁前言與結語。
            2. 使用【括號標題】分段。
            3. 段落式寫作 (不要條列)。
            
            【寫作指令】：
            請閱讀檢索資料中的 SOP 與維護手冊，歸納出 2 個最重要的段落。
            
            【排版格式】：
            【[自訂標題1]】：(通常是操作流程、設定步驟等)。
            內容：將步驟寫成一段流暢的教學文字。
            
            【[自訂標題2]】：(通常是校正、保養、或故障排除，請看資料決定)。
            內容：說明維護重點或常見問題解法。
            """
        }
    else: # Consumable (耗材類)
        return {
            "block_0_snippet": f"""
            {common_rules}
            【內容重點】：
            請針對關鍵字撰寫一段 80~100 字的精準定義。
            1. 定義與用途。
            2. 在實驗保護中的地位。
            3. 【品牌置入】：參考 {allowed_brands} 與 {product_types}，寫一句客觀的市場觀察描述。
            """,
            "block_1_definition": f"""
            {common_rules}
            【禁止事項】：絕對禁止出現任何具體品牌名稱。
            【寫作指令】：請閱讀資料，歸納出該耗材最重要的 3 個材質或設計特點。
            【排版格式】：
            1. [特點名稱]：...
            2. [特點名稱]：...
            3. [特點名稱]：...
            """,
            "block_2_application": f"""
            {common_rules}
            【禁止事項】：絕對禁止出現任何具體品牌名稱。
            【排版規則】：嚴禁前言結語。
            【寫作指令】：列出 3~5 個該耗材最關鍵的應用場景。
            【排版格式】：
            1. [場景名稱]：...
            """,
            "block_3_selection": f"""
            {common_rules}
            【禁止事項】：絕對禁止出現任何具體品牌名稱。
            【排版規則】：嚴禁前言結語。
            【寫作指令】：歸納選購時的 3 個關鍵考量點 (如材質相容性、潔淨度認證、包裝形式等，請依資料決定)。
            【排版格式】：
            1. [考量點名稱]：...
            2. [考量點名稱]：...
            3. [考量點名稱]：...
            """,
            "block_4_usage": f"""
            {common_rules}
            【禁止事項】：絕對禁止出現任何具體品牌名稱。
            【排版規則】：嚴禁前言結語，使用【括號標題】分段。
            【寫作指令】：歸納 2 個最重要的使用規範 (如無菌操作技巧、廢棄物處置、保存方式，請依資料決定)。
            【排版格式】：
            【[自訂標題1]】：...
            【[自訂標題2]】：...
            """
        }

def safe_parse_list(raw_input):
    if isinstance(raw_input, list): return raw_input
    raw_str = str(raw_input).strip()
    try:
        clean_str = raw_str.replace("```json", "").replace("```python", "").replace("```", "")
        return ast.literal_eval(clean_str)
    except:
        pass
    lines = raw_str.split('\n')
    parsed_items = []
    for line in lines:
        cleaned_line = re.sub(r'^\d+\.\s*|^-\s*', '', line.strip())
        if cleaned_line: parsed_items.append(cleaned_line)
    return parsed_items if parsed_items else [x.strip() for x in raw_str.split(",") if x.strip()]

# 3. 主流程
def run_seo_pipeline(seed_pack):
    main_seed = seed_pack['seeds'][0]
    category = seed_pack['category_type']
    brands = seed_pack['my_brands']
    prod_types = seed_pack.get('product_types', '多種規格')
    
    print(f"\n🚀 [Start] 啟動流程 V5.4 (RAG 內容解放版)")
    print(f"   種子: {main_seed} | 類別: {category}")
    
    # Phase 1: 固定查詢詞
    print("\n🔹 [Phase 1] 組裝固定區塊查詢詞...")
    final_allocation = get_fixed_query_plan(main_seed, category)
    
    # Phase 2: FAQ 蓄水池
    print("\n🔹 [Phase 2] 生成 FAQ 蓄水池...")
    generate_faq_prog = dspy.ChainOfThought(GenerateFAQ)
    ai_res = generate_faq_prog(seeds=str(seed_pack['seeds']), category_type=category)
    ai_candidates = safe_parse_list(ai_res.faq_questions)
    
    search_seeds = seed_pack['seeds'][:2]
    real_signals = validator.fetch_serp_signals(search_seeds)
    mixed_pool = validator.merge_and_tag(ai_candidates, real_signals, brands)
    
    # FAQ 過濾
    faq_list = []
    banned_faq_keywords = ["是什麼", "定義", "原理", "構造", "分類", "意思", "什麼是", "用途", "特點"]
    
    for item in mixed_pool:
        q_text = item['query']
        if any(banned in q_text for banned in banned_faq_keywords): continue
        if q_text.replace("?", "").strip() == main_seed: continue
        if item['type'] == 'PAA' and q_text not in faq_list:
            faq_list.append(q_text)
    
    for item in mixed_pool:
        if len(faq_list) >= 10: break
        q_text = item['query']
        if any(banned in q_text for banned in banned_faq_keywords): continue
        if q_text.replace("?", "").strip() == main_seed: continue
        if item['signal'] == 'Yellow' and q_text not in faq_list:
            faq_list.append(q_text)
            
    final_allocation["block_5_faq"] = faq_list
    print(f"   👉 FAQ 篩選完畢: {len(faq_list)} 題")

    # Phase 3: 寫作執行
    print("\n✍️ [Phase 3] 進入寫作階段 (Tavily Extract)...")
    
    writer_prog = dspy.ChainOfThought(WriteContent)
    prompt_library = get_writing_instructions(category, brands, prod_types)
    
    full_article = ""
    block_order = ["block_0_snippet", "block_1_definition", "block_2_application", "block_3_selection", "block_4_usage", "block_5_faq"]

    for block_name in block_order:
        queries = final_allocation.get(block_name, [])
        if not queries: queries = [main_seed]
        
        # 1. 取得指令
        if block_name == "block_5_faq":
            instruction = """
            【排版規則】：
            1. 純文字，一問一答。
            2. 不要使用粗體或任何 Markdown。
            3. 禁止提及任何品牌。
            4. 每個回答約 100-150 字，直接回答問題核心。
            """
        else:
            instruction = prompt_library.get(block_name, "請撰寫專業內容。")

        # 2. Tavily Extract
        search_query = queries[0]
        real_world_context = get_tavily_extract_context(search_query)
        
        # 3. 寫作
        print(f"   📝 撰寫中...")
        try:
            response = writer_prog(
                block_name=block_name,
                assigned_queries=str(queries),
                retrieved_context=real_world_context,
                specific_instructions=instruction,
                category_type=category,
                allowed_brands=brands
            )
            
            text = response.content
            full_article += f"\n\n=== {block_name.upper()} ===\n\n{text}"
            print(f"      ✅ 完成 (字數: {len(text)})")
            
        except Exception as e:
            print(f"      ❌ 寫作失敗: {e}")

    # 存檔
    safe_seed_name = main_seed.replace(" ", "_").replace("(", "").replace(")", "").replace("/", "-")
    filename = f"{safe_seed_name}_{category}_V5_4.txt"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(full_article)
    print(f"\n🎉 大功告成！檔案已儲存: {filename}")

if __name__ == "__main__":
    # 🟢 戰略控制台
    my_strategy = {
        "seeds": ["高壓消毒鍋", "滅菌釜", "Autoclave"],
        "category_type": "Equipment",
        "my_brands": "HUNG YI, TOMIN",
        "product_types": "自動/抽真空型、桌上型、乾燥型、乾燥儲水型、落地型"
    }
    run_seo_pipeline(my_strategy)