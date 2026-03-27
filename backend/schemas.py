from pydantic import BaseModel, Field
from typing import Optional, Literal, List
from enum import Enum


# ─── Enums ────────────────────────────────────────────────────────────────────

class VideoFormat(str, Enum):
    daily_wrap = "daily_wrap"
    breakout   = "breakout"
    sector     = "sector"
    ipo        = "ipo"
    earnings   = "earnings"

class Language(str, Enum):
    hinglish = "Hinglish"
    english  = "English"
    hindi    = "Hindi"

class OutputMode(str, Enum):
    visual_story = "visual_story"
    avatar       = "avatar"

class MistralModel(str, Enum):
    small = "mistral-small-latest"
    large = "mistral-large-latest"

class Tone(str, Enum):
    bullish  = "bullish"
    bearish  = "bearish"
    neutral  = "neutral"
    urgent   = "urgent"
    exciting = "exciting"

class VisualType(str, Enum):
    price_ticker     = "price_ticker"
    bar_chart        = "bar_chart"
    line_chart       = "line_chart"
    sparkline        = "sparkline"
    comparison_table = "comparison_table"
    gauge            = "gauge"
    number_card      = "number_card"
    text_reveal      = "text_reveal"
    outro_card       = "outro_card"

class SceneType(str, Enum):
    intro  = "intro"
    stock  = "stock"
    sector = "sector"
    ipo    = "ipo"
    chart  = "chart"
    outro  = "outro"


# ─── Scene data payloads ──────────────────────────────────────────────────────

class TickerData(BaseModel):
    symbol:    str
    price:     str
    change:    str
    direction: Literal["up", "down"]

class BarItem(BaseModel):
    label:   str
    value:   float = Field(ge=0, le=100)
    color:   Literal["green", "red", "blue", "amber", "white"] = "green"
    display: str

class GaugeData(BaseModel):
    label: str
    value: float = Field(ge=0, le=100)
    color: Literal["green", "red", "blue", "amber"] = "green"
    low:   str = "0x"
    high:  str = "100x"

class LinePoint(BaseModel):
    label: str
    value: float

class SparklineItem(BaseModel):
    label:  str
    value:  float
    trend:  Literal["up", "down"]
    points: List[float]

class ComparisonRow(BaseModel):
    label:     str
    a:         str
    b:         str
    highlight: Optional[Literal["a", "b", "none"]] = None

class ComparisonData(BaseModel):
    col_a: str
    col_b: str
    rows:  List[ComparisonRow]

class NumberData(BaseModel):
    value:  float
    label:  Optional[str] = None
    prefix: Optional[str] = None
    suffix: Optional[str] = None

class LowerThird(BaseModel):
    main: str
    sub:  Optional[str] = None


# ─── Scene ────────────────────────────────────────────────────────────────────

class Scene(BaseModel):
    id:               int
    type:             SceneType
    duration_seconds: int
    headline:         str
    subline:          str
    narration:        str
    visual_type:      VisualType
    ticker_data:      Optional[TickerData]      = None
    chart_data:       Optional[List[BarItem]]   = None
    line_data:        Optional[List[LinePoint]] = None
    sparkline_data:   Optional[List[SparklineItem]] = None
    comparison_data:  Optional[ComparisonData]  = None
    gauge_data:       Optional[GaugeData]       = None
    number_data:      Optional[NumberData]      = None
    lower_third:      Optional[LowerThird]  = None
    image_query:      Optional[str]         = None
    transition_type:  Optional[str]         = None
    audio_url:        Optional[str]         = None
    logo:             str = "ET MARKETS"


# ─── Video Brief (full AI output) ─────────────────────────────────────────────

class VideoBrief(BaseModel):
    title:         str
    total_seconds: int
    tone:          Tone
    scenes:        List[Scene]
    disclaimer:    str


# ─── API request / response models ───────────────────────────────────────────

class GenerateRequest(BaseModel):
    url:      Optional[str]  = None
    text:     Optional[str]  = None
    format:   VideoFormat    = VideoFormat.daily_wrap
    language: Language       = Language.hinglish
    model:    MistralModel   = MistralModel.small
    voice:    str            = "en-IN-W"
    output_mode: OutputMode  = OutputMode.visual_story

class PipelineStage(BaseModel):
    stage:   str
    label:   str
    status:  Literal["pending", "running", "done", "error"]
    detail:  Optional[str] = None

class GenerateResponse(BaseModel):
    success:     bool
    video_brief: Optional[VideoBrief] = None
    stages:      List[PipelineStage]  = []
    error:       Optional[str]        = None
