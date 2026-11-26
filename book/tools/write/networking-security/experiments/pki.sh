#!/bin/sh
# A three-level PKI (root -> intermediate -> leaf) with openssl, and the verification failures it shows.
# Run: sh pki.sh > pki_output.txt   (keys and certs go to /tmp/pki)
set -e
D=/tmp/pki; rm -rf $D; mkdir -p $D; cd $D
key() { openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out $1.key 2>/dev/null; }
key root; key int; key srv; key cli
openssl req -x509 -new -key root.key -subj "/CN=Example Root CA" -days 3650 -out root.crt \
  -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign"
openssl req -new -key int.key -subj "/CN=Example Issuing CA 1" -out int.csr
printf "basicConstraints=critical,CA:TRUE,pathlen:0\nkeyUsage=critical,keyCertSign,cRLSign\n" > int.ext
openssl x509 -req -in int.csr -CA root.crt -CAkey root.key -CAcreateserial -days 1825 -extfile int.ext -out int.crt 2>/dev/null
openssl req -new -key srv.key -subj "/CN=api.example.com" -out srv.csr
printf "subjectAltName=DNS:api.example.com\nextendedKeyUsage=serverAuth\nkeyUsage=critical,digitalSignature\nbasicConstraints=CA:FALSE\n" > srv.ext
openssl x509 -req -in srv.csr -CA int.crt -CAkey int.key -CAcreateserial -days 90 -extfile srv.ext -out srv.crt 2>/dev/null
openssl req -new -key cli.key -subj "/CN=billing-service" -out cli.csr
printf "extendedKeyUsage=clientAuth\nkeyUsage=critical,digitalSignature\nbasicConstraints=CA:FALSE\n" > cli.ext
openssl x509 -req -in cli.csr -CA int.crt -CAkey int.key -CAcreateserial -days 30 -extfile cli.ext -out cli.crt 2>/dev/null
cat srv.crt int.crt > srv-chain.crt; cat cli.crt int.crt > cli-chain.crt
echo "## leaf certificate (trimmed)"
openssl x509 -in srv.crt -noout -text | grep -E 'Issuer:|Subject:|Not Before|Not After|Public Key Algorithm|ASN1 OID|DNS:|TLS Web|Digital Signature|CA:FALSE|Signature Algorithm' | sort -u | sed 's/^ *//'
echo "## sizes (DER bytes)"
for c in root int srv; do printf "%s %s\n" $c $(openssl x509 -in $c.crt -outform DER | wc -c); done
echo "## verify with the intermediate supplied"
openssl verify -CAfile root.crt -untrusted int.crt srv.crt
echo "## verify without the intermediate"
openssl verify -CAfile root.crt srv.crt 2>&1 | tail -2 || true
echo "## hostname check"
openssl verify -CAfile root.crt -untrusted int.crt -verify_hostname api.example.com srv.crt
openssl verify -CAfile root.crt -untrusted int.crt -verify_hostname www.example.com srv.crt 2>&1 | tail -2 || true
echo "## 100 days from now"
openssl verify -CAfile root.crt -untrusted int.crt -attime $(( $(date +%s) + 100*86400 )) srv.crt 2>&1 | tail -2 || true
echo "## client cert used as server cert (purpose check)"
openssl verify -CAfile root.crt -untrusted int.crt -purpose sslserver cli.crt 2>&1 | tail -2 || true
