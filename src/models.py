# src/models.py
from typing import List
from pydantic import BaseModel, Field

# --- Stage 1 (保留原本的) ---
class QueryItem(BaseModel):
    query_text: str
    intent_type: str
    rationale: str

class ExpandedQueries(BaseModel):
    queries: List[QueryItem]

# --- Stage 2: 評分與路由的新模型 ---
class Stage2Output(BaseModel):
    # Block 0 (摘要) 通常依賴 Block 1 的資料，所以不需要獨立搜尋詞，共用即可。
    
    block1_definition_queries: List[str] = Field(
        description="分配給 [Block 1 定義與規格] 的高價值查詢詞 (Informational)。"
    )
    block2_application_queries: List[str] = Field(
        description="分配給 [Block 2 應用場景] 的高價值查詢詞 (Long-tail/Context)。"
    )
    block3_selection_queries: List[str] = Field(
        description="分配給 [Block 3 選購指南] 的高價值查詢詞 (Transactional)。"
    )
    block4_maintenance_queries: List[str] = Field(
        description="分配給 [Block 4 使用與維護] 的高價值查詢詞 (Pain Points/Procedural)。"
    )
    block5_faq_queries: List[str] = Field(
        description="分配給 [Block 5 FAQ] 的剩餘高價值查詢詞。"
    )