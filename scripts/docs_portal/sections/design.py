"""Bilingual design documents, in reading order."""

PAGES = [
    (
        "design/vllm-oot-integration",
        "vLLM OOT 플러그인",
        "vLLM OOT integration",
        "API Server, EngineCore, Worker 사이에서 HAT이 관측하는 지점을 찾습니다.",
        "Locate the HAT observation points across API Server, EngineCore and Worker.",
        "호출과 상태 이동의 접점",
        "Where operators and state transfers meet",
        "EngineCore가 이번 스텝의 토큰을 정하면 Worker가 attention과 expert 연산을 호출합니다. OOT 플러그인은 장치 선택, 연산 등록, attention, KV 연결을 각각 담당합니다. 슬롯 크기가 다르면 같은 블록 이동도 두 프로세스가 다른 바이트 수로 해석합니다.",
        "EngineCore chooses the step's tokens and the worker invokes attention and expert operators. Device selection, custom operations, attention and KV transfers use distinct extension points. Scheduler and worker must agree on slot size to assign the same bytes to a block transfer.",
    ),
    (
        "design/privateuse1-meta-capture",
        "PrivateUse1과 Meta 캡처",
        "PrivateUse1 and Meta capture",
        "가중치를 올리지 않고 호출 순서와 텐서 메타데이터를 기록합니다.",
        "Record call order and tensor metadata without loading checkpoint weights.",
        "로드 후와 forward 후의 검사",
        "Checks after load and forward",
        "가중치가 호스트나 장치에 실체화되면 긴 모델을 캡처할 때 메모리가 고갈될 수 있습니다. 로드 시점과 forward 직후에 물리 가중치 할당을 각각 확인하세요. 형상과 자료형은 HATIR 입력으로 보존하고 수치 정확도는 별도 실행에서 검증합니다.",
        "Materialized weights can exhaust memory during long-model capture. Check physical weight allocation after loading and again after forward. Preserve shapes and dtypes for HATIR and validate numerical results in a separate execution.",
    ),
    (
        "design/host-v1-cpu-model",
        "Host V1 CPU 모델",
        "Host V1 CPU model",
        "호스트 준비 시간과 장치가 이전 일을 마친 시점을 같은 타임라인에 놓습니다.",
        "Place host readiness and device availability on a common timeline.",
        "CPU 지연이 노출되는 조건",
        "When CPU delay reaches the critical path",
        "다음 배치는 준비와 장치 반환이 모두 끝나야 시작합니다. 준비가 먼저 끝나면 CPU 단축분이 장치 대기에 가려집니다. Host6 오차를 읽을 때는 launch, IPC spin 및 스케줄링을 구분하고 같은 관측 프로토콜끼리 비교하세요.",
        "The next batch starts when both the host and the device are ready. A host improvement can be hidden behind device occupancy. For Host6, separate launch, IPC spin and scheduling time and match both sides to the same measurement protocol.",
    ),
]
