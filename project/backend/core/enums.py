"""
공용 Enum 정의. 프로젝트 전반의 분류 키를 한 곳에서 관리한다.
"""
from enum import Enum
from typing import Optional, Union


class PresentationType(str, Enum):
    """
    발표 모드. DB(`presentations.pres_type`)에 저장되며 프론트엔드가 입력한다.
    WEBCAM: 카메라 1:1 발표 (줌, 녹화 등)
    STAGE:  청중 앞 무대 발표 (강연, 데모데이 등)
    GENERAL: 자동 판별
    """
    WEBCAM = "WEBCAM"
    STAGE = "STAGE"
    GENERAL = "GENERAL"

    @classmethod
    def normalize(cls, value: Optional[Union[str, "PresentationType"]]) -> "PresentationType":
        """
        입력값을 PresentationType으로 안전하게 변환.
        legacy 키(interview/academic/sales/ir/intro 등)는 GENERAL로 매핑.
        알 수 없거나 None 이면 GENERAL.
        """
        if isinstance(value, cls):
            return value
        if not value:
            return cls.GENERAL
        v = str(value).strip().upper()
        try:
            return cls(v)
        except ValueError:
            return cls.GENERAL

    @property
    def label_ko(self) -> str:
        return {
            "WEBCAM": "웹캠 발표",
            "STAGE": "무대 발표",
            "GENERAL": "일반 발표",
        }[self.value]
