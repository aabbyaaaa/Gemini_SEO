# main.py
import os
import json
from dotenv import load_dotenv
from src.stages.stage1_expansion import Stage1QueryExpander
from src.stages.stage2_scoring import Stage2Scorer

load_dotenv()

def main():
    # --- 1. 設定輸入 ---
    seeds = ["微量吸管", "移液器", "Micropipette"]
    # 這裡未來可以加入 brand_list，但在 Stage 1/2 主要是用來擴充與分類，Stage 4 才比較需要
    
    # --- 2. 執行 Stage 1 (擴充) ---
    expander = Stage1QueryExpander()
    stage1_result = expander.run(seeds)
    
    if not stage1_result or not stage1_result['queries']:
        print("Stage 1 failed. Aborting.")
        return

    # --- 3. 執行 Stage 2 (路由) ---
    scorer = Stage2Scorer()
    stage2_result = scorer.run(stage1_result)
    
    # --- 4. 輸出結果與檢查 ---
    if stage2_result:
        os.makedirs('output', exist_ok=True)
        
        # 存檔方便除錯
        with open('output/stage2_routed.json', 'w', encoding='utf-8') as f:
            json.dump(stage2_result, f, ensure_ascii=False, indent=2)
            
        print("\n--- Stage 2 Routing Preview ---")
        print(f"Block 1 (Specs): {stage2_result['block1_definition_queries']}")
        print(f"Block 2 (Uses) : {stage2_result['block2_application_queries']}")
        print(f"Block 3 (Buy)  : {stage2_result['block3_selection_queries']}")
        print(f"Block 4 (Maint): {stage2_result['block4_maintenance_queries']}")
        print(f"Block 5 (FAQ)  : {stage2_result['block5_faq_queries']}")
    else:
        print("Stage 2 failed.")

if __name__ == "__main__":
    main()