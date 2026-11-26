// Start N virtual (or platform) threads that all block on one latch.
import java.util.concurrent.CountDownLatch;
public class VThreads {
    public static void main(String[] a) throws Exception {
        int n = Integer.parseInt(a[0]); boolean virtual = a[1].equals("virtual");
        CountDownLatch gate = new CountDownLatch(1), started = new CountDownLatch(n);
        Thread[] ts = new Thread[n];
        long t0 = System.nanoTime();
        for (int i = 0; i < n; i++) {
            Runnable r = () -> { started.countDown(); try { gate.await(); } catch (InterruptedException e) {} };
            ts[i] = virtual ? Thread.ofVirtual().start(r) : Thread.ofPlatform().stackSize(64 * 1024).start(r);
        }
        started.await();
        System.out.printf("java: %d %s threads started in %.0f ms%n", n, a[1], (System.nanoTime() - t0) / 1e6);
        gate.countDown(); for (Thread t : ts) t.join();
    }
}
