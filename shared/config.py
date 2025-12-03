"""Configuration management using Pydantic Settings."""

import yaml
from pathlib import Path
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class OllamaConfig(BaseModel):
    """Ollama provider configuration."""
    model: str
    base_url: str = "http://ollama:11434"
    temperature: float = 0.7
    max_tokens: int = 2000


class HuggingFaceConfig(BaseModel):
    """HuggingFace provider configuration."""
    model: str
    api_base: str = "https://api-inference.huggingface.co/models"
    width: int = 1024
    height: int = 1024
    num_inference_steps: int = 30


class LLMProviders(BaseModel):
    """LLM provider configurations."""
    default: str = "ollama"
    ollama: Optional[OllamaConfig] = None


class ImageProviders(BaseModel):
    """Image generation provider configurations."""
    default: str = "huggingface"
    huggingface: Optional[HuggingFaceConfig] = None


class VLMProviders(BaseModel):
    """VLM provider configurations."""
    default: str = "ollama"
    ollama: Optional[OllamaConfig] = None


class ProvidersConfig(BaseModel):
    """All provider configurations."""
    llm: LLMProviders
    image: ImageProviders
    vlm: VLMProviders


class GenerationConfig(BaseModel):
    """Generation parameters."""
    num_prompts: int = 5
    image_format: str = "PNG"
    save_path: str = "./data/images"


class EvaluationConfig(BaseModel):
    """Evaluation parameters."""
    few_shot_examples: int = 3
    pctr_scale: float = 0.0
    pctr_max: float = 1.0


class AppSettings(BaseSettings):
    """Application settings from environment variables."""
    ollama_base_url: str = Field(default="http://ollama:11434", env="OLLAMA_BASE_URL")
    huggingface_api_key: Optional[str] = Field(default=None, env="HUGGINGFACE_API_KEY")
    database_url: str = Field(default="sqlite:///./data/creativa.db", env="DATABASE_URL")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_format: str = Field(default="json", env="LOG_FORMAT")

    class Config:
        env_file = ".env"
        case_sensitive = False


class Config:
    """Main configuration class."""

    def __init__(self, config_path: Optional[Path] = None):
        """Initialize configuration from YAML file and environment."""
        if config_path is None:
            config_path = Path(__file__).parent.parent / "config" / "settings.yaml"
        
        self.config_path = config_path
        self.settings = AppSettings()
        self._load_yaml_config()

    def _load_yaml_config(self) -> None:
        """Load YAML configuration file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")
        
        with open(self.config_path, "r", encoding="utf-8") as f:
            yaml_data = yaml.safe_load(f)
        
        self.providers = ProvidersConfig(**yaml_data.get("providers", {}))
        self.generation = GenerationConfig(**yaml_data.get("generation", {}))
        self.evaluation = EvaluationConfig(**yaml_data.get("evaluation", {}))

    def get_llm_config(self) -> Dict[str, Any]:
        """Get LLM provider configuration."""
        provider_name = self.providers.llm.default
        if provider_name == "ollama" and self.providers.llm.ollama:
            config = self.providers.llm.ollama.model_dump()
            config["base_url"] = self.settings.ollama_base_url
            return config
        raise ValueError(f"Unsupported LLM provider: {provider_name}")

    def get_image_config(self) -> Dict[str, Any]:
        """Get image generation provider configuration."""
        provider_name = self.providers.image.default
        if provider_name == "huggingface" and self.providers.image.huggingface:
            config = self.providers.image.huggingface.model_dump()
            config["api_key"] = self.settings.huggingface_api_key
            return config
        raise ValueError(f"Unsupported image provider: {provider_name}")

    def get_vlm_config(self) -> Dict[str, Any]:
        """Get VLM provider configuration."""
        provider_name = self.providers.vlm.default
        if provider_name == "ollama" and self.providers.vlm.ollama:
            config = self.providers.vlm.ollama.model_dump()
            config["base_url"] = self.settings.ollama_base_url
            return config
        raise ValueError(f"Unsupported VLM provider: {provider_name}")


# Global configuration instance
_config: Optional[Config] = None


def get_config() -> Config:
    """Get global configuration instance."""
    global _config
    if _config is None:
        _config = Config()
    return _config




