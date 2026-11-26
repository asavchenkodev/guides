// frame_loop.cpp: one pipeline instance = one stream, one execution context, its own slots.
struct CandBuf { int count; Candidate c[kMaxCand]; };     // 4 B + 1024 x 24 B, in pinned host memory

struct Slot {                                             // one per frame in flight, allocated at start-up
  cudaEvent_t start, preDone, netDone, done;
  CandBuf* dCand;                                         // device side
  CandBuf* hCand;                                         // pinned host side (cudaHostAlloc)
  FrameMeta meta;                                         // camera id, exposure timestamp, buffer handle
};

void Pipeline::submit(CameraFrame const& f) {            // camera thread; returns after ~0.1-2 ms of CPU
  Slot& s = slots_[next_++ % kSlots];                     // kSlots = frames in flight + 1
  waitForIspFence(f, stream_);                            // the GPU waits for the ISP, the CPU does not
  cudaEventRecord(s.start, stream_);
  preprocessNv12<<<preGrid_, preBlock_, 0, stream_>>>(f.luma, f.chroma, f.pitch, det_.input());
  cudaEventRecord(s.preDone, stream_);
  det_.enqueue();                                         // enqueueV3: queues the network's kernels
  cudaEventRecord(s.netDone, stream_);
  cudaMemsetAsync(&s.dCand->count, 0, sizeof(int), stream_);
  decode<<<(kLocations + 255) / 256, 256, 0, stream_>>>(det_.logits(), det_.ltrb(), kThreshLogit,
                                                        s.dCand->c, &s.dCand->count, kMaxCand);
  cudaMemcpyAsync(s.hCand, s.dCand, sizeof(CandBuf), cudaMemcpyDeviceToHost, stream_);
  cudaEventRecord(s.done, stream_);
  s.meta = f.meta;
  ready_.push(&s);                                        // bounded queue to the post-processing thread
}

void Pipeline::postLoop() {                               // post-processing thread
  while (Slot* s = ready_.pop()) {
    cudaEventSynchronize(s->done);                        // the one blocking call per frame
    int n = std::min(s->hCand->count, kMaxCand);
    Detections d = topkNms(s->hCand->c, n, /*iou=*/0.5f);
    float preMs, netMs, postMs;
    cudaEventElapsedTime(&preMs, s->start, s->preDone);
    cudaEventElapsedTime(&netMs, s->preDone, s->netDone);
    cudaEventElapsedTime(&postMs, s->netDone, s->done);
    publish(d, s->meta, Timing{preMs, netMs, postMs, s->hCand->count - n});
  }
}
