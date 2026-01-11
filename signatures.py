import dspy

# ==========================================
# Stage 1: 3x15 廣度查詢詞生成 (The Wide Net)
# ==========================================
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


# ==========================================
# Stage 2: 智能分發器 (The Dispatcher)
# ==========================================
class DispatchQueries(dspy.Signature):
    """
    Map search queries to specific article blocks (0-5) based on SEO intent and Search Signals.
    
    Block Constraints:
    - Block 0 (Featured Snippet): Must use high-volume, definition-based queries for direct answers.
    - Block 1 (Definition): Principles, ISO standards, specs, materials.
    - Block 2 (Applications): Scenarios, experiments, use cases.
    - Block 3 (Selection): Comparisons, buying criteria, brand attributes (no specific models).
    - Block 4 (Usage): Maintenance, SOP, calibration, troubleshooting.
    - Block 5 (FAQ): PRIORITIZE queries tagged as 'PAA' (People Also Ask) or specific long-tail questions.
    
    CRITICAL STRATEGY:
    1. 'signal' == 'Green' (PAA/Related): These are VERIFIED user demands. 
       - If it's a specific question (PAA), prioritize for Block 5 (FAQ).
       - If it's a topic keyword (Related), prioritize for Block 0, 2, 3.
    2. 'signal' == 'Yellow' (AI_Generated): These are potential AUTHORITY builders or BLUE OCEAN topics.
       - Use these to fill gaps in Block 1 (Specs) or Block 4 (Maintenance).
    3. Discard queries that are redundant, low quality, or off-topic.
    """
    
    # 輸入：包含 Metadata 的結構化列表 (字串形式的 JSON 或 List)
    queries_with_metadata = dspy.InputField(desc="List of query objects. Example: [{'query': '...', 'type': 'PAA', 'signal': 'Green'}, ...]")
    
    # 輸出：JSON 格式的分配表
    allocation_json = dspy.OutputField(desc="""
    JSON object mapping. Keys must be exactly: 
    ['block_0_snippet', 'block_1_definition', 'block_2_application', 'block_3_selection', 'block_4_usage', 'block_5_faq']. 
    Values are lists of selected query strings.
    """)