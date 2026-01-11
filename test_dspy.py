import dspy
import os

# ---------------------------------------------------------
# 1. 設定模型 (Configuration)
# ---------------------------------------------------------
# 請填入你的 API Key，建議從環境變數讀取比較安全
# os.environ["OPENAI_API_KEY"] = "sk-......"

# 設定使用 OpenAI 的 GPT-4o (推薦用於邏輯規劃)
# max_tokens 可以設大一點，因為我們要產出 45 個查詢詞
lm = dspy.LM('openai/gpt-4o', api_key=os.getenv("OPENAI_API_KEY"))

# 啟用設定
dspy.configure(lm=lm)

# ---------------------------------------------------------
# 2. 定義 Signature (我們剛討論完的 Stage 1)
# ---------------------------------------------------------
class GenerateQueries(dspy.Signature):
    """
    Generate a diverse set of search queries for an SEO article based on a specific topic.
    You must adopt three distinct perspectives to ensure breadth and depth:
    1. Beginner/General: Definitions, basic concepts, broad questions.
    2. Expert/Technical: Implementation details, specs, standards, troubleshooting.
    3. Trends/Critique: Comparisons, pros/cons, market trends, specific edge cases.
    """
    
    # 輸入
    topic = dspy.InputField(desc="The main topic of the article (e.g., 'Micro-pipette selection').")
    
    # 輸出 (強制要求三個視角)
    beginner_queries = dspy.OutputField(desc="List of 15 queries from a Beginner/General perspective.")
    expert_queries = dspy.OutputField(desc="List of 15 queries from an Expert/Technical perspective.")
    longtail_queries = dspy.OutputField(desc="List of 15 queries from a Trends/Critique/Long-tail perspective.")

# ---------------------------------------------------------
# 3. 執行測試 (Execution)
# ---------------------------------------------------------
def main():
    # 建立一個預測模組 (Predictor)
    # ChainOfThought 會讓 LLM 在輸出前先進行思考，品質會比直接 Predict 更好
    generate_queries = dspy.ChainOfThought(GenerateQueries)

    # 測試主題
    test_topic = "微量吸管 (Micropipette) 選購與維護"
    print(f"正在為主題 '{test_topic}' 生成查詢詞...\n")

    # 執行生成
    response = generate_queries(topic=test_topic)

    # ---------------------------------------------------------
    # 4. 顯示結果
    # ---------------------------------------------------------
    print("--- 🟢 新手/入門視角 (Beginner) ---")
    print(response.beginner_queries)
    
    print("\n--- 🔵 專家/技術視角 (Expert) ---")
    print(response.expert_queries)
    
    print("\n--- 🟣 趨勢/批判視角 (Long-tail) ---")
    print(response.longtail_queries)

    # 查看 DSPy 實際送出了什麼 Prompt (Debug 用)
    # lm.inspect_history(n=1)

if __name__ == "__main__":
    main()
