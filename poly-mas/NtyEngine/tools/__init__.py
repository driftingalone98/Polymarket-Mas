"""
工具调用模块
提供外部工具接口，如网络搜索等
"""

from .search import (
    NtyNewsAgency,    
    NtyNewsResponse, 
    print_response_summary
)

__all__ = [
    "NtyNewsAgency", 
    "NtyNewsResponse", 
    "print_response_summary"
]
