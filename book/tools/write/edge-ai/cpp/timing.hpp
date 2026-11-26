// One record per frame; the pipeline fills it, a logger thread drains a lock-free ring of them.
struct FrameTiming {
  uint64_t exposureNs;      // middle of exposure, camera clock (PTP or the SoC's time base)
  uint64_t submitNs;        // CPU, when submit() started, converted to the same time base
  float preMs, netMs, postGpuMs;   // GPU spans from cudaEventElapsedTime
  uint64_t resultNs;        // CPU, when the detections were published
  uint16_t camera;
  uint16_t candidatesLost;  // decode overflow: count above kMaxCand
};
// end-to-end = resultNs - exposureNs; queueing = submitNs - (arrival of the buffer); report p50/p99/p99.9/max
