import dspy
import os
import ast
from dotenv import load_dotenv
from signatures import MineRealQuestions, GenerateFallbackFAQ, WriteFAQAnswer
# 引入更新後的 client
from tavily_client import get_tavily_extract_context

# 設定
load_dotenv()
lm = dspy.LM('openai/gpt-4o', api_key=os.getenv("OPENAI_API_KEY"))
dspy.configure(lm=lm)

def safe_parse_list(raw_input):
    try:
        s = str(raw_input).strip().replace("```json", "").replace("```python", "").replace("```", "")
        return ast.literal_eval(s)
    except:
        return []

def run_faq_mining_test():
    # 🟢 測試參數
    chinese_seed = "微量吸管"
    english_seed = "Micropipette" 
    category = "Equipment"

    print(f"\n🚀 [測試開始] V6.2 FAQ 完整生成與匯出")
    print(f"   種子: {chinese_seed} | EN: {english_seed}")

    # ==========================================
    # Phase 1: 廣譜挖掘 (Mining)
    # ==========================================
    print("\n🔹 [Phase 1] 挖掘真實問題...")
    mining_queries = [
        f"{english_seed} common myths and mistakes",
        f"{english_seed} troubleshooting guide",
        f"{english_seed} reddit discussion questions"
    ]
    
    combined_context = ""
    for q in mining_queries:
        # 注意：這裡現在會回傳兩個值，我們只需要 context
        ctx, _ = get_tavily_extract_context(q, max_urls=1) 
        combined_context += ctx + "\n\n"

    print(f"   🧪 AI 提煉中...")
    miner = dspy.ChainOfThought(MineRealQuestions)
    res = miner(raw_content=combined_context, category_type=category)
    mined_questions = safe_parse_list(res.real_user_questions)
    
    # ==========================================
    # Phase 2: 過濾與保底
    # ==========================================
    print("\n🔹 [Phase 2] 過濾與保底...")
    final_questions = []
    banned = ["是什麼", "定義", "用途", "推薦", "怎麼選", "SOP", "步驟"]
    
    for q in mined_questions:
        if any(b in q for b in banned): continue
        if len(q) < 5: continue
        final_questions.append(q)

    # 動態保底
    if len(final_questions) < 5:
        print("   ⚠️ 問題不足，生成保底問題...")
        fb_prog = dspy.ChainOfThought(GenerateFallbackFAQ)
        fb_res = fb_prog(english_seed=english_seed, category_type=category)
        fallback_list = safe_parse_list(fb_res.fallback_questions)
        needed = 10 - len(final_questions)
        final_questions.extend(fallback_list[:needed])
    
    print(f"   ✅ 最終定案 ({len(final_questions)}題): {final_questions}")

    # ==========================================
    # Phase 3: 找解答並寫作 (含存檔)
    # ==========================================
    print("\n🔹 [Phase 3] 逐題找解答並寫作 (Exporting to file)...")
    writer = dspy.ChainOfThought(WriteFAQAnswer)
    
    # 準備匯出內容
    export_content = f"FAQ Report for {chinese_seed} ({english_seed})\n"
    export_content += "="*60 + "\n\n"
    
    # 跑完所有問題 (移除限制)
    for i, q in enumerate(final_questions):
        print(f"\n   [{i+1}/{len(final_questions)}] 處理問題: {q}")
        
        # 搜解答
        solve_query = f"{english_seed} {q} solution fix explanation"
        
        # 取得 Context 和 網址
        solution_context, source_urls = get_tavily_extract_context(solve_query, max_urls=1)
        
        print(f"      📝 撰寫中...")
        ans_res = writer(question=q, retrieved_context=solution_context)
        answer_text = ans_res.answer
        
        print(f"      ✅ 完成")

        # 寫入匯出字串
        export_content += f"Q{i+1}: {q}\n"
        export_content += f"A: {answer_text}\n"
        export_content += f"[參考來源]:\n"
        for url in source_urls:
            export_content += f" - {url}\n"
        export_content += "-"*40 + "\n\n"

    # ==========================================
    # Phase 4: 匯出檔案
    # ==========================================
    filename = "faq_report.txt"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(export_content)
    
    print(f"\n🎉 全部完成！FAQ 已匯出至: {filename}")
    print(f"請打開該檔案查看完整問答與來源網址。")

if __name__ == "__main__":
    run_faq_mining_test()