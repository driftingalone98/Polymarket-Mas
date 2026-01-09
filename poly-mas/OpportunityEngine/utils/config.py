"""
Opportunity Engine 配置管理模块

此模块使用 pydantic-settings 管理 Opportunity Engine 的配置，支持从环境变量和 .env 文件自动加载。
"""

from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional


# 计算 .env 优先级：优先当前工作目录，其次项目根目录
PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
CWD_ENV: Path = Path.cwd() / ".env"
ENV_FILE: str = str(CWD_ENV if CWD_ENV.exists() else (PROJECT_ROOT / ".env"))


class Config(BaseSettings):
    """
    Opportunity Engine 全局配置；支持 .env 和环境变量自动加载。
    """
    
    # ======================= LLM 相关 =======================
    llm_api_key: str = Field(..., description="LLM API密钥")
    llm_base_url: Optional[str] = Field(None, description="LLM接口BaseUrl")
    llm_model_name: str = Field(..., description="LLM模型名称")
    
    # ====================== 数据库配置 ======================
    db_host: Optional[str] = Field(None, description="数据库主机")
    db_port: int = Field(5432, description="数据库端口号（PostgreSQL默认5432）")
    db_user: Optional[str] = Field(None, description="数据库用户名")
    db_password: Optional[str] = Field(None, description="数据库密码")
    db_name: Optional[str] = Field(None, description="数据库名称")
    db_charset: str = Field("utf8mb4", description="数据库字符集")
    
    # ================== 搜索参数配置 ====================
    max_search_results_for_llm: int = Field(0, description="供LLM用搜索结果最大数，0表示不限制")
    max_content_length: int = Field(500000, description="搜索最大内容长度")
    max_reflections: int = Field(2, description="最大反思轮数")
    
    # ================== 输出配置 ====================
    output_dir: str = Field("opportunity_engine_streamlit_reports", description="输出目录")
    save_intermediate_states: bool = Field(True, description="是否保存中间状态")
    
    class Config:
        env_file = ENV_FILE
        env_prefix = ""
        case_sensitive = False
        extra = "allow"


def load_config(config_file: Optional[str] = None) -> Config:
    """
    加载配置
    
    Args:
        config_file: 配置文件路径（可选）
        
    Returns:
        Config: 配置对象
    """
    if config_file:
        # 如果提供了配置文件路径，从该文件加载
        # 注意：pydantic-settings 使用 model_config 来设置 env_file
        from pydantic import ConfigDict
        return Config(model_config=ConfigDict(env_file=config_file))
    else:
        # 否则使用默认的 .env 文件
        return Config()


# 注意：不在模块级别创建 settings 实例，避免导入时立即加载配置
# 配置应该在运行时通过 load_config() 或显式传入 Config 对象来加载
# 这样可以避免在环境变量未设置时导入失败

