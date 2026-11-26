// Per-iteration time of the same loop: watch the JVM go from interpreter to C1 to C2.
public class Warmup {
    static long kernel(int[] lat, int threshold) {
        long slow = 0, sum = 0;
        for (int i = 0; i < lat.length; i++) {
            int v = lat[i];
            sum += v;
            if (v > threshold) slow += (v * 31L) % 7 + 1;
        }
        return slow * 1_000_003L + sum;
    }
    public static void main(String[] a) {
        int n = 1_000_000; int[] lat = new int[n]; long s = 7;
        for (int i = 0; i < n; i++) { s = (s * 6364136223846793005L + 1442695040888963407L); lat[i] = (int) ((s >>> 33) % 400); }
        long chk = 0;
        for (int it = 1; it <= 40; it++) {
            long t0 = System.nanoTime(); chk += kernel(lat, 300); long t1 = System.nanoTime();
            System.out.printf("%d %.3f%n", it, (t1 - t0) / 1e6);
        }
        System.err.println("checksum " + chk);
    }
}
