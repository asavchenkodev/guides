// build_engine.cpp: offline engine build (TensorRT 10.x C++ API); run on the target or an identical board.
#include <NvInfer.h>
#include <NvOnnxParser.h>
#include <fstream>
#include <iostream>
#include <memory>

using namespace nvinfer1;

class Logger : public ILogger {
  void log(Severity sev, char const* msg) noexcept override {
    if (sev <= Severity::kWARNING) std::cerr << "[TRT] " << msg << '\n';
  }
} gLogger;

int main() {
  std::unique_ptr<IBuilder> builder{createInferBuilder(gLogger)};
  std::unique_ptr<INetworkDefinition> net{builder->createNetworkV2(0)};
  std::unique_ptr<nvonnxparser::IParser> parser{nvonnxparser::createParser(*net, gLogger)};
  if (!parser->parseFromFile("detector.onnx", static_cast<int>(ILogger::Severity::kWARNING))) return 1;

  std::unique_ptr<IBuilderConfig> cfg{builder->createBuilderConfig()};
  cfg->setMemoryPoolLimit(MemoryPoolType::kWORKSPACE, size_t{256} << 20);  // scratch for kernel tactics
  // Precision comes from the graph: Q/DQ nodes from PTQ or QAT and FP16 casts on sensitive layers.
  // A weakly typed TensorRT 10 build would add cfg->setFlag(BuilderFlag::kFP16); TensorRT 11 removed that.

  IOptimizationProfile* prof = builder->createOptimizationProfile();   // owned by the builder
  prof->setDimensions("images", OptProfileSelector::kMIN, Dims4{1, 3, 544, 960});
  prof->setDimensions("images", OptProfileSelector::kOPT, Dims4{4, 3, 544, 960});
  prof->setDimensions("images", OptProfileSelector::kMAX, Dims4{4, 3, 544, 960});
  cfg->addOptimizationProfile(prof);

  std::unique_ptr<IHostMemory> plan{builder->buildSerializedNetwork(*net, *cfg)};
  if (!plan) return 1;
  std::ofstream("detector.engine", std::ios::binary)
      .write(static_cast<char const*>(plan->data()), static_cast<std::streamsize>(plan->size()));
}
