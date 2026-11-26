// detector_trt.cpp: load the engine once at start-up, then only enqueue per frame.
#include <NvInferRuntime.h>
#include <cuda_fp16.h>
#include <cuda_runtime_api.h>
#include <memory>
#include <stdexcept>
#include <vector>

constexpr int kLocations = 10710, kClasses = 8;

class Detector {
 public:
  Detector(std::vector<char> const& blob, nvinfer1::ILogger& log, cudaStream_t stream) : stream_{stream} {
    runtime_.reset(nvinfer1::createInferRuntime(log));
    engine_.reset(runtime_->deserializeCudaEngine(blob.data(), blob.size()));
    if (!engine_) throw std::runtime_error("engine was built for another TensorRT version or GPU");
    ctx_.reset(engine_->createExecutionContext());

    for (int32_t i = 0; i < engine_->getNbIOTensors(); ++i) {   // refuse to start on a surprise
      char const* name = engine_->getIOTensorName(i);
      expectIo(name, engine_->getTensorIOMode(name), engine_->getTensorDataType(name),
               engine_->getTensorShape(name));                   // -1 marks a dynamic dimension
    }
    ctx_->setInputShape("images", nvinfer1::Dims4{1, 3, 544, 960});

    // Every buffer is allocated once, at the largest shape the pipeline will use.
    check(cudaMalloc(&input_, size_t{3} * 544 * 960 * sizeof(__half)));
    check(cudaMalloc(&logits_, size_t{kClasses} * kLocations * sizeof(__half)));
    check(cudaMalloc(&ltrb_, size_t{4} * kLocations * sizeof(__half)));
    ctx_->setTensorAddress("images", input_);
    ctx_->setTensorAddress("logits", logits_);
    ctx_->setTensorAddress("ltrb", ltrb_);
  }
  ~Detector() { cudaFree(input_); cudaFree(logits_); cudaFree(ltrb_); }

  // Queues the network's kernels on the stream and returns; nothing has necessarily run yet.
  void enqueue() { if (!ctx_->enqueueV3(stream_)) throw std::runtime_error("enqueueV3 failed"); }

  __half* input() const { return static_cast<__half*>(input_); }
  __half const* logits() const { return static_cast<__half const*>(logits_); }
  __half const* ltrb() const { return static_cast<__half const*>(ltrb_); }

 private:
  static void check(cudaError_t e) { if (e != cudaSuccess) throw std::runtime_error(cudaGetErrorString(e)); }
  void expectIo(char const* name, nvinfer1::TensorIOMode, nvinfer1::DataType, nvinfer1::Dims);  // elsewhere

  cudaStream_t stream_;
  std::unique_ptr<nvinfer1::IRuntime> runtime_;          // members are destroyed bottom-up:
  std::unique_ptr<nvinfer1::ICudaEngine> engine_;        // context, then engine, then runtime
  std::unique_ptr<nvinfer1::IExecutionContext> ctx_;
  void* input_{};
  void* logits_{};
  void* ltrb_{};
};
