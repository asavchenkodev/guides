"""End-matter additions for Chapter 12 (C++ inference integration). Used by apply_cpp.py."""

CHEAT_ROWS = """<tr><th scope="row">Raw detector outputs vs compacted candidates</th><td>257 KB FP16 (10 710 × 12) vs 4 B + ≤ 1024 × 24 B; typically 50–300 used</td></tr>
<tr><th scope="row">CPU cost of enqueueV3 on an embedded Arm core</th><td>≈ 0.5–2 ms for 50–150 kernels; a CUDA graph launch costs about one kernel launch</td></tr>
<tr><th scope="row">Batching four synchronised cameras (model of Figure 12.4)</th><td>GPU busy 13.5 vs 18.0 ms per period; worst latency 13.5 vs 18.0 ms; with 8 ms arrival spread the batch's worst latency is 21.5 vs 10.0 ms</td></tr>
<tr><th scope="row">Engine load at start-up</th><td>a few hundred ms to a few s for 30–100 MB, plus lazy kernel loading on the first inference</td></tr>
"""

CHEAT_CARDS = """<div><h4>Engine vs context</h4><p>The engine is loaded once and shared; each concurrently running pipeline gets its own execution context.</p></div>
<div><h4>Hot path</h4><p>No allocation, no blocking call per frame except one event wait at the end.</p></div>
<div><h4>Stream</h4><p>One frame's pre-processing, network, decode and copy queued in order; the CPU returns at once.</p></div>
<div><h4>CUDA graph</h4><p>One launch instead of a hundred, with fixed addresses: one graph per slot.</p></div>
<div><h4>GPU decode</h4><p>Threshold logits and compact survivors on the GPU; the CPU reads kilobytes, not the raw maps.</p></div>
<div><h4>Batching</h4><p>Saves GPU time, costs waiting for the last camera; free only with synchronised cameras.</p></div>
"""

Q1 = [
 ("What does a C++ inference module create at start-up, and what does it do per frame?", "Basic",
  "At start-up it reads and deserializes the engine, creates an execution context and a CUDA stream per pipeline instance, allocates every buffer (input, outputs, candidate buffers, events) once at the largest size, imports the camera buffers so the GPU can address them, binds tensor addresses and runs a warm-up frame. Per frame it only queues work on the stream: wait for the ISP fence, preprocess into the bound input, enqueue the network, decode, copy a few kilobytes of candidates, record an event. One thread waits on that event, runs top-k and NMS and publishes the result with its timestamps."),
 ("What is the difference between a TensorRT engine and an execution context?", "Basic",
  "The engine holds the weights, the compiled kernels and the memory plan of one network for one GPU and TensorRT version; it is large and read-only, and is shared. The execution context holds the state of one inference: the activation memory, the selected input shape and the bound tensor addresses. A context must not be used by two threads at once, so each pipeline that runs concurrently gets its own context, and the engine is loaded only once."),
 ("What does enqueueV3 do, and why does a timer around it mislead?", "Intermediate",
  "It queues the network's kernels on the given CUDA stream, using the tensor addresses and the input shape set on the context, and returns. The GPU may not have started yet. A CPU timer around it measures the submission cost, typically 0.5–2 ms on an embedded core, not the inference. GPU time is measured with CUDA events recorded on the same stream before and after, and end-to-end time at the point where the pipeline already waits for the result."),
 ("How do you make ONNX Runtime's C++ API fit a real-time GPU pipeline?", "Intermediate",
  "Use IoBinding to bind inputs and outputs to device buffers the pipeline owns, so Run neither allocates outputs nor copies the input; give the CUDA provider the pipeline's stream through the user_compute_stream option so its kernels are ordered with the pre- and post-processing kernels; set the run option that disables the synchronisation at the end of Run so the call only enqueues; and check at start-up that no node fell back to the CPU provider."),
 ("Why decode detector outputs on the GPU?", "Intermediate",
  "The raw outputs are large (257 KB in FP16 for the running example, 86 000 class scores) but only a few hundred locations pass the threshold. A kernel with one thread per location compares the best logit with the threshold's logit, and survivors reserve slots in a bounded buffer with an atomic counter. The CPU then copies and sorts a few kilobytes instead of scanning everything, and the GPU work costs microseconds because the data is already there."),
 ("How does zero-copy look in CUDA code on DRIVE OS?", "Advanced",
  "Camera buffers are allocated through NvSciBuf with attributes for camera, ISP and CUDA. At start-up each one is imported with cudaImportExternalMemory and mapped with cudaExternalMemoryGetMappedBuffer (pitch-linear) or as a mipmapped array (block-linear), which gives a device pointer or array on the same physical memory. Per frame the stream waits on the ISP's NvSciSync fence with cudaWaitExternalSemaphoresAsync, the preprocessing kernel reads the buffer directly, and the pipeline signals its own fence when it has finished reading so the buffer returns to the camera pool early."),
 ("What are CUDA graphs good for in an inference pipeline, and what is their limitation?", "Advanced",
  "A graph records a sequence of stream operations, including a captured enqueueV3, and replays it with one launch, which cuts the CPU cost of queuing a frame from hundreds of launches to one and trims the gaps between kernels. The limitation is that addresses and launch parameters are baked in. Rotating camera buffers and per-slot result buffers need one graph per slot, a fixed staging input, or patching kernel node parameters per frame; enqueueV3 must have been called once before capture."),
]

Q2 = [
 ("Why must a perception process not allocate GPU or host memory per frame?", "Why",
  "Allocation takes locks inside the driver or allocator, has no bounded duration, can fail when memory is fragmented after hours of operation, and on some platforms synchronises the device. Each of these turns into latency spikes or rare failures that do not appear in short tests. Allocating everything at start-up makes the per-frame path deterministic in memory use and turns an out-of-memory condition into a start-up failure, where it is visible and harmless."),
 ("What if one kernel in the process is launched without a stream argument?", "What if",
  "It goes to the legacy default stream, which synchronises with all other blocking streams, so it waits for every camera's work and every later work waits for it. The cameras and networks are serialised and the latency rises for all of them, while nothing reports an error. Creating streams with cudaStreamNonBlocking or compiling with per-thread default streams, and passing streams explicitly everywhere, prevents it."),
 ("Why can batching four cameras make latency worse even though it saves GPU time?", "Why",
  "A batch starts only when its last frame has arrived. Free-running cameras deliver frames with arbitrary phase, so the first camera's frame can wait almost a frame period for the last. In the model of Figure 12.4 with an 8 ms arrival spread, inferring on arrival gives a worst latency of 10.0 ms while the batch gives 21.5 ms, although the batch keeps the GPU busy for 13.5 ms instead of 18.0 ms. With hardware-synchronised cameras the batch is better on both counts."),
 ("What if the decode kernel's candidate buffer overflows in a dense scene?", "What if",
  "The kernel stops writing at the buffer's end, but the atomic counter keeps counting, so the CPU knows how many candidates were lost. The detections are then a subset chosen by arrival order, not by score, which is wrong in exactly the dense scenes that matter. Size the buffer from measured counts on the densest validation scenes with a margin, report overflows as a diagnostic, and if they occur, raise the threshold slightly in the kernel or keep a per-block top-k before the global compaction."),
 ("Why should the engine file, and not the ONNX file, be the released artefact on NVIDIA targets?", "Why",
  "The builder chooses kernels by timing them, so two builds of the same ONNX file can differ in kernels, precision placement and the last bits of the outputs. Only the engine that was validated is known to behave as validated. The engine is also tied to a TensorRT version and GPU architecture, so it is rebuilt and revalidated when either changes, with the ONNX file, build options and timing cache kept to reproduce it."),
 ("What if a CUDA kernel in the inference process makes an illegal memory access?", "What if",
  "The error is reported asynchronously at a later synchronising call, possibly in another thread, and it is sticky: the CUDA context is corrupted and every later CUDA call in the process fails. The process cannot recover by itself and must be restarted. Running inference in its own supervised process limits the damage to one service that the platform restarts within a defined time, and a debug build with compute-sanitizer finds the faulty kernel before it ships."),
 ("Why give each camera a latest-frame-wins hand-over instead of a queue?", "Why",
  "If processing a frame takes longer than the frame period for a while, a queue keeps every frame and the latency grows with each one until the load drops, and on a loaded SoC it may never drop. Replacing the waiting frame with the newest one bounds the latency at about one frame period plus processing time and turns overload into dropped frames, which are counted and visible. A perception result about the newest frame is worth more than one about a frame that is already old."),
]

GLOSSARY = [
 ("gl-cuda-event", "CUDA event", "A marker recorded on a stream; the GPU completes it when it reaches it. Used to wait for work and to time GPU spans."),
 ("gl-cuda-graph", "CUDA graph", "A recorded sequence of kernels, copies and dependencies that is replayed with one launch; addresses and parameters are fixed at capture."),
 ("gl-cuda-stream", "CUDA stream", "An in-order queue of GPU work; the CPU call that queues work returns at once, and different streams may overlap."),
 ("gl-exec-context", "Execution context (TensorRT)", "The per-inference state of an engine: activation memory, input shape and bound tensor addresses. Not thread-safe; one per concurrent pipeline."),
 ("gl-external-memory", "External memory import", "Mapping a buffer allocated by another driver (NvSciBuf, dma-buf, Vulkan) into CUDA as a device pointer without copying."),
 ("gl-iobinding", "IoBinding (ONNX Runtime)", "Binding a session's inputs and outputs to existing buffers, often on the device, so Run neither allocates nor copies."),
 ("gl-letterbox", "Letterbox", "Scaling an image with its aspect ratio kept and padding the rest of the network input; the offset must be undone on the boxes."),
 ("gl-opt-profile", "Optimization profile", "TensorRT's declared minimum, optimal and maximum shape of each dynamic input; the runtime must choose a shape inside it."),
 ("gl-compaction", "Stream compaction", "Writing only the elements that pass a test into a dense output, here with an atomic counter that hands out slots."),
 ("gl-strongly-typed", "Strongly typed network", "A TensorRT network whose tensor types follow from the graph (casts, Q/DQ) instead of builder precision flags; mandatory since TensorRT 11."),
]

READING = """<li>NVIDIA TensorRT documentation, C++ API: <code>IRuntime</code>, <code>ICudaEngine</code>, <code>IExecutionContext</code> (<code>enqueueV3</code>, <code>setTensorAddress</code>, <code>setInputConsumedEvent</code>), and the sections on CUDA graphs and thread safety; the public headers in the NVIDIA/TensorRT repository (<code>include/NvInferRuntime.h</code>) are the most precise reference.</li>
<li>ONNX Runtime documentation: C/C++ API, IoBinding, the CUDA and TensorRT execution providers and their options (<code>user_compute_stream</code>, engine cache).</li>
<li>NVIDIA CUDA C++ Programming Guide: streams, events, CUDA graphs, stream priorities and external resource interoperability (external memory and semaphores, NvSciBuf/NvSciSync).</li>
<li>NVIDIA Nsight Systems and NVTX documentation: timelines with CPU ranges, CUDA API calls and kernels in one view.</li>
"""
