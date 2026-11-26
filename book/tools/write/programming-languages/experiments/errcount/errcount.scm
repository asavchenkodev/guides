(use-modules (ice-9 rdelim) (srfi srfi-1))

(define (count-errors port table)
  (let ((line (read-line port)))
    (if (eof-object? line)
        table
        (let* ((fields (string-split line #\space))   ; ts method path status latency
               (path (list-ref fields 2))
               (status (string->number (list-ref fields 3))))
          (when (>= status 500)
            (hash-set! table path (+ 1 (hash-ref table path 0))))
          (count-errors port table)))))               ; tail call: a loop, no stack growth

(define (top-n table n)
  (take (sort (hash-map->list cons table)
              (lambda (a b) (or (> (cdr a) (cdr b))
                                (and (= (cdr a) (cdr b)) (string<? (car a) (car b))))))
        (min n (hash-count (const #t) table))))

(for-each (lambda (kv) (format #t "~a ~a~%" (car kv) (cdr kv)))
          (top-n (call-with-input-file (cadr (command-line))
                   (lambda (port) (count-errors port (make-hash-table))))
                 3))
