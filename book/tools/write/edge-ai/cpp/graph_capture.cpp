// Once per slot, after one ordinary enqueueV3 (TensorRT finishes lazy set-up on the first call):
cudaGraph_t graph;
cudaStreamBeginCapture(stream_, cudaStreamCaptureModeThreadLocal);
det_.enqueue();
cudaMemsetAsync(&s.dCand->count, 0, sizeof(int), stream_);
decode<<<(kLocations + 255) / 256, 256, 0, stream_>>>(det_.logits(), det_.ltrb(), kThreshLogit,
                                                      s.dCand->c, &s.dCand->count, kMaxCand);
cudaMemcpyAsync(s.hCand, s.dCand, sizeof(CandBuf), cudaMemcpyDeviceToHost, stream_);
cudaStreamEndCapture(stream_, &graph);
cudaGraphInstantiate(&s.graphExec, graph, 0);   // keep one executable graph per slot

// Per frame: preprocessing is launched normally with this frame's camera buffer, then one graph launch
// replaces about a hundred kernel launches. The addresses inside the graph are fixed.
preprocessNv12<<<preGrid_, preBlock_, 0, stream_>>>(f.luma, f.chroma, f.pitch, det_.input());
cudaGraphLaunch(s.graphExec, stream_);
