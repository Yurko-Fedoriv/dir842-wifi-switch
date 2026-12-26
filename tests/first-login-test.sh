#!/bin/bash
# Can the owner log in to a freshly installed router?  Runs overlay/bin/ssh-up and the router's own Dropbear (emulated) with empty settings and a key
# built into the image, and logs in from this computer.  usage: tests/first-login-test.sh      (a few seconds; needs the output of tools/build-userland.sh)
set -euo pipefail
cd "$(dirname "$0")/.."; T=$(mktemp -d); N=dir842-login-$$; trap 'docker rm -f $N > /dev/null 2>&1 || true; rm -rf "$T"' EXIT
ssh-keygen -q -t ed25519 -N '' -f "$T/right"; ssh-keygen -q -t ed25519 -N '' -f "$T/wrong"
docker run -d --name $N -p 127.0.0.1::22 -v "$PWD:/w:ro" -v "$T/right.pub:/etc/authorized_keys:ro" dir842-build bash -euc '
  # libraries in place instead of "qemu -L": that would show Dropbear another folder as /, with another owner, and it refuses such keys
  cp -L /w/build/client/sdk/rtl819x/toolchain/rsdk-1.5.5-5281-*/lib/{*.so.0,libgcc_s.so.1} /lib/; mkdir -p /flash /var/tmp
  for p in dropbear dropbearkey; do printf "#!/bin/sh\nexec qemu-mips-static /w/build/client/dropbear/dropbearmulti $p \"\$@\"\n" > /usr/local/bin/$p; chmod +x /usr/local/bin/$p; done
  echo "root:x:0:0:root:/:/bin/sh" > /var/tmp/passwd; cat /var/tmp/passwd > /etc/passwd; ln -s flash/ssh /.ssh
  sh /w/overlay/bin/ssh-up; sleep 100' > /dev/null
P=$(docker port $N 22 | head -1 | sed 's/.*://')
try() { ssh -F none -i "$1" -o IdentitiesOnly=yes -o IdentityAgent=none -o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=3 -p "$P" root@127.0.0.1 echo hello 2>&1; }
for i in $(seq 20); do o=$(try "$T/right") && break || sleep .5; done
[ "$o" = hello ] && echo "ok    the key built into the image opens the door" || { echo "FAIL  $o"; docker logs $N; exit 1; }
! o=$(try "$T/wrong") && echo "$o" | grep -q "Permission denied (publickey)" && echo "ok    another key does not, and there is no password login" || { echo "FAIL  $o"; exit 1; }
