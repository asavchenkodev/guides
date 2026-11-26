import java.io.IOException;
import java.nio.file.*;
import java.util.*;
import java.util.stream.*;

public class ErrCount {
    record Hit(String path, int status) {}

    public static void main(String[] args) throws IOException {
        try (Stream<String> lines = Files.lines(Path.of(args[0]))) {
            Map<String, Long> errors = lines
                .map(l -> l.split(" "))                       // ts method path status latency
                .map(f -> new Hit(f[2], Integer.parseInt(f[3])))
                .filter(h -> h.status() >= 500)
                .collect(Collectors.groupingBy(Hit::path, Collectors.counting()));
            errors.entrySet().stream()
                .sorted(Map.Entry.<String, Long>comparingByValue().reversed()
                        .thenComparing(Map.Entry.comparingByKey()))
                .limit(3)
                .forEach(e -> System.out.println(e.getKey() + " " + e.getValue()));
        }
    }
}
