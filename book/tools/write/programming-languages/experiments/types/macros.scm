;; Code is data: a program is a list, and a macro is a function from code to code.
(define expr '(+ 1 (* 2 3)))                 ; a quoted list, not a computation
(display (car expr)) (newline)               ; => +
(display (eval expr (interaction-environment))) (newline)   ; => 7

;; A macro that adds timing around any expression, written in the language itself.
(define-syntax timed
  (syntax-rules ()
    ((_ label body ...)
     (let ((t0 (get-internal-real-time)))
       (let ((result (begin body ...)))
         (format #t "~a took ~a ms~%" label
                 (quotient (* 1000 (- (get-internal-real-time) t0)) internal-time-units-per-second))
         result)))))

(define (fib n) (if (< n 2) n (+ (fib (- n 1)) (fib (- n 2)))))
(display (timed "fib 25" (fib 25))) (newline)

;; What the compiler sees after expansion (first lines):
(use-modules (ice-9 pretty-print) (language tree-il))
(pretty-print (tree-il->scheme (macroexpand '(timed "x" (fib 5)))))
