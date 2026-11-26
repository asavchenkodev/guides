// Once per camera buffer of the pool (DRIVE OS: buffers allocated through NvSciBuf for camera, ISP and CUDA).
cudaExternalMemoryHandleDesc md{};
md.type = cudaExternalMemoryHandleTypeNvSciBuf;
md.handle.nvSciBufObject = bufObj;
md.size = bufSize;
cudaExternalMemory_t ext;
check(cudaImportExternalMemory(&ext, &md));

cudaExternalMemoryBufferDesc bd{};                        // pitch-linear layout: map as a plain buffer
bd.offset = 0;
bd.size = bufSize;
void* devPtr;                                             // the same DRAM the ISP writes; nothing is copied
check(cudaExternalMemoryGetMappedBuffer(&devPtr, ext, &bd));

// Per frame: the stream (not the CPU) waits for the ISP's NvSciSync fence before preprocessing reads the buffer.
cudaExternalSemaphoreWaitParams wp{};
wp.params.nvSciSync.fence = &ispFence;
check(cudaWaitExternalSemaphoresAsync(&ispSem, &wp, 1, stream));
