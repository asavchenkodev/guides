// detector_ort.cpp: the same network through ONNX Runtime's C++ API with the CUDA execution provider.
#include <onnxruntime_cxx_api.h>
#include <cuda_runtime_api.h>
#include <array>

Ort::Env env{ORT_LOGGING_LEVEL_WARNING, "detector"};             // one per process

Ort::Session makeSession(cudaStream_t stream) {
  Ort::SessionOptions so;
  so.SetGraphOptimizationLevel(GraphOptimizationLevel::ORT_ENABLE_ALL);
  so.SetIntraOpNumThreads(1);                    // threads for operators that fall back to the CPU

  OrtCUDAProviderOptionsV2* cuda = nullptr;
  Ort::ThrowOnError(Ort::GetApi().CreateCUDAProviderOptions(&cuda));
  Ort::ThrowOnError(Ort::GetApi().UpdateCUDAProviderOptionsWithValue(cuda, "user_compute_stream", stream));
  so.AppendExecutionProvider_CUDA_V2(*cuda);     // providers are tried in the order they are appended
  Ort::GetApi().ReleaseCUDAProviderOptions(cuda);
  return Ort::Session{env, "detector.onnx", so};
}

struct OrtDetector {
  Ort::Session session;
  Ort::IoBinding io{session};
  Ort::RunOptions run;

  OrtDetector(cudaStream_t stream, void* dInput, void* dLogits, void* dLtrb) : session{makeSession(stream)} {
    Ort::MemoryInfo gpu{"Cuda", OrtDeviceAllocator, 0, OrtMemTypeDefault};
    std::array<int64_t, 4> in{1, 3, 544, 960};
    std::array<int64_t, 3> lg{1, 8, 10710}, bx{1, 4, 10710};
    auto f16 = ONNX_TENSOR_ELEMENT_DATA_TYPE_FLOAT16;
    io.BindInput("images", Ort::Value::CreateTensor(gpu, dInput, 3 * 544 * 960 * 2, in.data(), 4, f16));
    io.BindOutput("logits", Ort::Value::CreateTensor(gpu, dLogits, 8 * 10710 * 2, lg.data(), 3, f16));
    io.BindOutput("ltrb", Ort::Value::CreateTensor(gpu, dLtrb, 4 * 10710 * 2, bx.data(), 3, f16));
    run.AddConfigEntry("disable_synchronize_execution_providers", "1");   // return without waiting
  }
  void enqueue() { session.Run(run, io); }       // no allocation, no copy, no wait
};
