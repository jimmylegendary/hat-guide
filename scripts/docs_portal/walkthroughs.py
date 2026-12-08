"""Worked examples shared by the web guides and print editions.

Double brackets denote Veridraft metric bindings. Other numerical inputs
are either pinned fixture parameters or explicitly worked assumptions.
"""

EXAMPLES = {
    "01-runtime": (
        ("호스트가 앞설 때와 장치가 앞설 때", "When the host or the device arrives first"),
        [
            ("Platform에서 장치를 선택하고 AttentionBackend와 CustomOp로 연산을 연결한다. KVConnector는 스케줄러와 워커가 옮길 블록을 전달한다. PrivateUse1에서 BF16 형상 [2, 128]을 캡처하면 논리 크기는 2 × 128 × 2 = 512 B이고 물리 GPU 할당은 0 B다.",
             "Platform selects the device. AttentionBackend and CustomOp route operations. KVConnector conveys block transfers between scheduler and worker. Capturing a BF16 [2, 128] shape on PrivateUse1 records 2 × 128 × 2 = 512 logical bytes with 0 B allocated on the GPU."),
            ("손계산에서 호스트가 8 µs에 준비되고 장치가 11 µs에 비며 커널이 5 µs 걸린다고 두자. 시작은 max(8, 11) = 11 µs, 종료는 16 µs다. 호스트 완료를 6 µs로 당겨도 종료는 16 µs다.",
             "For a worked trace, let the host be ready at 8 µs, the device free at 11 µs and the kernel cost 5 µs. Start at max(8, 11) = 11 µs and finish at 16 µs. Finishing host work at 6 µs still gives 16 µs."),
            ("두 번째 호출의 호스트 준비가 19 µs이고 장치 비용이 4 µs라면 max(19, 16) + 4 = 23 µs다. 장치는 3 µs 동안 비어 있다. 호스트 단계별 시간을 합산할 때는 이 대기 구간을 따로 표시한다.",
             "If the next call is ready at 19 µs and costs 4 µs on the device, it finishes at max(19, 16) + 4 = 23 µs. The device idles for 3 µs. When reading the host-stage totals, mark the interval the device spent waiting.")
        ],
        [("호출", "Call"), ("Host ready (µs)", "Host ready (µs)"), ("Device free (µs)", "Device free (µs)"), ("Finish (µs)", "Finish (µs)")],
        [("A", "8", "11", "16"), ("B", "19", "16", "23")]),
    "02-hardware": (
        ("L2 잔여량과 링크 상한", "Residual L2 and the link ceiling"),
        [
            ("트윈의 capacity_bytes는 바이트 단위 용량이고 instances 또는 count는 병렬 유닛 수다. bandwidth_bps는 이 예제에서 초당 바이트, clock_hz는 초당 사이클을 준다. 대역폭과 용량은 서로 다른 항에 대입한다.",
             "The twin declares capacity_bytes in bytes and instances or count as parallel multiplicity. Here bandwidth_bps supplies bytes per second and clock_hz supplies cycles per second. Capacity and bandwidth enter different terms."),
            ("영구 L2 예산은 max(0, L2 − SM 수 × 스케줄러 수 × 로컬 예산)이다. 표의 KiB를 1024로 나눠 MiB로 바꾼 뒤 뺀다. AD102에서는 96 − 55.46875 = 40.53125 MiB(42,500,096 B)가 남는다. GA100과 GH100에서는 예약분이 L2보다 커서 0 B다.",
             "Budget persistent L2 as max(0, L2 − SMs × schedulers × local allowance). Divide KiB by 1024 before subtracting from MiB. AD102 leaves 96 − 55.46875 = 40.53125 MiB (42,500,096 B). GA100 and GH100 reserve more than their available L2, leaving 0 B."),
            ("Gen4 ×16의 인코딩 후 선로 상한은 16 GT/s × 16 × (128/130) ÷ 8 = [[VDLineRate]] GB/s다. H100의 관측 D2H 하단 [[VDSpillLow]] GB/s를 이 값으로 나누면 약 90.5%다. Gen5 ×8도 같은 급의 상한을 갖는다. 처리량만으로 협상 토폴로지를 식별할 수 없다. H100의 전송 방향별 관측 8건에서 전송 시간 MAPE는 v5.1의 55.08%에서 협상된 링크를 반영한 v5.2의 10.30%로 줄었다.",
             "For Gen4 ×16 the encoded line ceiling is 16 GT/s × 16 × (128/130) ÷ 8 = [[VDLineRate]] GB/s. Divide the lower observed H100 D2H rate of [[VDSpillLow]] GB/s by that ceiling to get about 90.5%. Gen5 ×8 has the same line-rate class. Payload throughput alone cannot identify the negotiated topology. Across the 8 directional observations on H100, transfer-time MAPE fell from 55.08% in v5.1 to 10.30% in v5.2 with the negotiated link.")
        ],
        [("트윈", "Twin"), ("L2 (MiB)", "L2 (MiB)"), ("예약 (KiB)", "Reserved (KiB)"), ("잔여", "Residual")],
        [("AD102","96","142 × 4 × 100","40.53125 MiB"),("GA100","40","108 × 4 × 164","0 B"),("GH100 PCIe","50","114 × 4 × 228","0 B")]),
    "03-kernels": (
        ("한 타일에서 실행 비용까지", "From one tile to an execution cost"),
        [
            ("계산 예제로 M=N=K=16, BF16 A·B, FP32 C·D를 둔다. D = A × B + C에서 A와 B를 HBM에서 한 번씩 읽으면 2 × 16² × 2 = 1024 B다. C 읽기와 D 쓰기는 각각 1024 B다. 인접 CTA가 L2에서 A·B를 재사용하면 두 번째 operand 읽기 1024 B가 HBM 트래픽에서 빠진다.",
             "Assume M=N=K=16, BF16 A and B, and FP32 C and D. For D = A × B + C, one cold fetch of A and B costs 2 × 16² × 2 = 1024 B. Reading C and writing D each costs 1024 B. A second CTA reusing both operands from L2 avoids a second 1024 B HBM fetch."),
            ("K를 8씩 나누면 한 단계의 SMEM은 (16 × 8 + 8 × 16) × 2 = 512 B다. 두 버퍼는 1024 B, 누산 레지스터는 CTA 전체 256 × 4 = 1024 B다. 예시 SMEM 예산 48 KiB로는 최대 48 CTA가 들어가며 최종 상주는 스레드·레지스터 한도와의 최솟값이다.",
             "Split K into two stages of 8. Each SMEM stage holds (16 × 8 + 8 × 16) × 2 = 512 B. Two buffers use 1024 B. Accumulator registers hold 256 × 4 = 1024 B across the CTA. An illustrative 48 KiB SMEM budget admits at most 48 such CTAs before thread and register limits."),
            ("설명용 처리율을 256 MAC/cycle로 두면 TensorCore 연산 하한은 16³ ÷ 256 = 16 cycles다. 후속 softmax의 256개 값에 SIMT 뺄셈 32개/cycle, SFU exp2f 16개/cycle를 가정하면 각각 8, 16 cycles다. 종속·전송·겹침이 실제 경과 시간을 결정한다.",
             "At an assumed 256 MAC/cycle the Tensor Core floor is 16³ ÷ 256 = 16 cycles. For 256 subsequent softmax elements, assuming 32 SIMT subtracts/cycle and 16 SFU exp2f/cycle gives 8 and 16 cycles. Dependencies, movement and overlap determine elapsed time."),
            ("공개 예제의 MLA는 [1,16,576] query를 [128,1,576] latent KV와 결합한다. MoE는 top-k=2에서 라우팅·정렬·두 행렬곱과 축약을 계산한다. DeepEP 예제의 4 × 2048 × 2 = 16384 B는 복제 전 입력이다. derive_deep_ep_contract가 레이아웃을 정하고 외부 transport 비용 요청은 DeepEPUnsupportedBoundary에서 끝난다.",
             "The public MLA example pairs a [1,16,576] query with [128,1,576] latent KV. The MoE example uses top-k=2 and costs routing, alignment, expert GEMMs and reduction. DeepEP has 4 × 2048 × 2 = 16384 B of input before duplication. derive_deep_ep_contract establishes layout. An external transport cost request raises DeepEPUnsupportedBoundary.")
        ],
        [("공개 빌더 예제","Public builder example"),("Backing (B)","Backing (B)"),("분석 시간 (µs)","Analytical time (µs)")],
        [("mla.py","237568","1.648"),("moe.py","12624160","6.191"),("deepep.py","—","—")]),
    "04-state": (
        ("페이지 반올림과 스필 시간", "Page rounding and spill time"),
        [
            ("표는 랭크 하나의 바이트다. 2048개 토큰에서 Dense GQA는 2048 ÷ 16 = 128페이지다. 128 × 524288 = [[VDDenseTwoKiState]] B가 된다. MLA rank 512는 같은 페이지 수에 497664 B를 곱한다.",
             "The table counts bytes on one rank. At 2048 tokens dense GQA needs 2048 ÷ 16 = 128 pages. Multiplying by 524288 gives [[VDDenseTwoKiState]] B. MLA rank 512 multiplies the same page count by 497664 B."),
            ("Hybrid는 ceil(2048 / [[VDHybridTokens]]) = 4페이지다. 4 × [[VDHybridBlock]] + [[VDHybridRecurrent]] = [[VDHybridTwoKiState]] B다. 마지막 항은 활성 recurrent 상태이므로 페이지마다 더하지 않는다.",
             "Hybrid needs ceil(2048 / [[VDHybridTokens]]) = 4 pages. The bill is 4 × [[VDHybridBlock]] + [[VDHybridRecurrent]] = [[VDHybridTwoKiState]] B. Add active recurrent state once per active state, outside the page multiplier."),
            ("64 MiB를 H100의 관측 D2H [[VDSpillLow]] GB/s로 보낸다고 두면 payload 시간은 67108864 ÷ ([[VDSpillLow]] × 10⁹) ≈ 2.35 ms다. 고정 시작 비용은 별도다. 이 식은 HBF의 장치 지연을 교정하지 않는다.",
             "Sending 64 MiB at the observed H100 D2H rate of [[VDSpillLow]] GB/s gives 67108864 ÷ ([[VDSpillLow]] × 10⁹) ≈ 2.35 ms of payload time, before fixed startup. The calculation supplies no HBF device latency calibration."),
            ("고정 커넥터 시험은 128 GiB HBF + 128 GiB CXL = 256 GiB를 선언한다. 초기 materialized host RAM은 풀 데이터 기준 0 B다. 실제 블록을 저장하거나 스필할 때 목적 풀에서 슬롯이 생기고 마지막 키를 퇴거하면 0 B로 돌아간다. 미출시 HBF 장치의 접근 지연은 가설이다.",
             "The pinned connector fixture declares 128 GiB HBF + 128 GiB CXL = 256 GiB. Initial materialized host RAM for pool data is 0 B. Storing or spilling a block materializes a destination slot. Evicting the last key returns materialized bytes to zero. Access latency for a future HBF device remains hypothetical.")
        ],
        [("토큰","Tokens"),("Dense GQA","Dense GQA"),("Hybrid","Hybrid"),("MLA 512","MLA 512")],
        [(str(tokens), *(f"[[VD{family}{key}KiState]]" for family in ("Dense","Hybrid","Latent"))) for tokens,key in [(2048,"Two"),(8192,"Eight"),(16384,"Sixteen"),(32768,"ThirtyTwo"),(65536,"SixtyFour")]]),
    "05-validation": (
        ("비교 대상을 고정하고 잔차를 읽기", "Freeze a cohort and interpret its residuals"),
        [
            ("동일 도착·프롬프트·세션·장치 조건 안에서 예시 후보 A=(10 ms, 8 GiB), B=(12 ms, 9 GiB), C=(9 ms, 10 GiB)를 비교한다. 지연과 메모리가 모두 작을수록 좋다면 A는 B를 지배한다. A와 C는 하나씩 유리해 둘 다 frontier에 남는다.",
             "Within identical arrivals, prompts, sessions and device conditions, take illustrative candidates A=(10 ms, 8 GiB), B=(12 ms, 9 GiB) and C=(9 ms, 10 GiB). Minimizing both quantities eliminates B because A dominates it. A and C each win one axis and both survive."),
            ("12/02-A1은 브리지와 SMEM을 함께 바꿨다. 원장 ns의 차를 10⁶으로 나누면 +[[VDPilotDelta]] ms다. 부호는 느려졌음을 뜻한다. 각 변경의 기여를 구하려면 브리지만 바꾼 경우와 SMEM만 바꾼 경우를 각각 비교해야 한다.",
             "The 12/02-A1 pilot changed the bridge and SMEM together. Subtract baseline ns from joint ns, then divide by 10⁶ to obtain +[[VDPilotDelta]] ms. The positive sign means the simulated run took longer. To separate the effects, repeat the comparison once with only the bridge change and once with only the SMEM change."),
            ("L1 논리 바이트 보존 오차는 0.00%다. 4×A100 물리 [[VDCasesAll]]건에서는 케이스별 절대 백분율 오차를 평균한다. 별도 72건 정준 회귀는 KPI·cases 구획의 0-bit 차이를 확인한다. Stage B는 같은 [[VDTransferCases]]건에서 v5.1 사전예측과 v5.2 사후수리를 각각 비교한다.",
             "L1 logical byte conservation has 0.00% error. Physical MAPE on [[VDCasesAll]] cases on 4×A100 averages per-case absolute percentage errors. A separate 72-case regression checks zero-bit differences in KPI and cases sections. Stage B.1 compares v5.1 blind prediction and v5.2 post-observation repair on the same [[VDTransferCases]] cases."),
            ("Stage B.1 전체 28건의 공식 Live HBM 오차는 기동 시점의 점유량을 포함해 6.65%다. H100에서 고아 프로파일러의 초과 점유분만 빼면 전체 평균은 [[VDOrphanAll]]%(약 2.61%)다. H100 관측을 vLLM 프로세스 기준으로 바꿔 전체 평균을 다시 구하면 [[VDProcessAll]]% (약 2.60%)다. H100 8건만 모으면 두 진단의 평균은 각각 [[VDOrphanHopper]]%와 [[VDProcessHopper]]%다.",
             "Across all 28 Stage B.1 cases, official Live HBM MAPE is 6.65% with startup occupancy included. Removing excess orphan-profiler occupancy on H100 gives [[VDOrphanAll]]% (about 2.61%) across those same cases. Replacing H100 observations with vLLM process memory and averaging across all cases gives [[VDProcessAll]]% (about 2.60%). Restricted to the eight H100 cases, the same diagnostics give [[VDOrphanHopper]]% and [[VDProcessHopper]]%, respectively.")
        ],
        [("모집단","Population"),("Live HBM MAPE (%)","Live HBM MAPE (%)"),("Makespan MAPE (%)","Makespan MAPE (%)")],
        [("4×A100 · n=[[VDCasesAll]]","[[VDLiveHbmMape]]","[[VDMakespanMapeAll]]"),("B.1 v5.1 · blind · n=[[VDTransferCases]]","[[VDBlindHbm]]","[[VDBlindSpan]]"),("B.1 v5.2 · repair · n=[[VDTransferCases]]","[[VDRepairHbm]]","[[VDRepairSpan]]"),("B v5.3 · reevaluation · n=[[VDTransferCases]]","[[VDFinalHbm]]","[[VDFinalSpan]]")])
}
