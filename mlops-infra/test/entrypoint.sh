#!/bin/bash
set -e

echo "Starting k3s server..."

# Configure insecure registry
mkdir -p /etc/rancher/k3s
cat > /etc/rancher/k3s/registries.yaml <<EOF
mirrors:
  "172.28.0.22:5000":
    endpoint:
      - "http://172.28.0.22:5000"
configs:
  "172.28.0.22:5000":
    tls:
      insecure_skip_verify: true
EOF

# Start k3s server in the background
nohup /usr/local/bin/k3s server \
    --disable=traefik \
    --disable=servicelb \
    --disable=metrics-server \
    --write-kubeconfig-mode=644 \
    --write-kubeconfig=/root/.kube/config \
    --kube-apiserver-arg=service-node-port-range=1-65535 \
    --snapshotter=native \
    > /var/log/k3s.log 2>&1 &

# Wait for k3s to be ready
echo "Waiting for k3s to be ready (this may take 30-60 seconds)..."
sleep 10

# Wait for API server to respond
for i in {1..30}; do
    if /usr/local/bin/kubectl get --raw /healthz > /dev/null 2>&1; then
        echo "k3s is ready!"
        /usr/local/bin/kubectl get nodes
        break
    fi
    echo "Waiting... ($i/30)"
    sleep 2
done

# Setup kubeconfig for SSH user
echo "Setting up kubeconfig for test_user..."
mkdir -p /home/test_user/.kube
cp /root/.kube/config /home/test_user/.kube/config
chown -R test_user:test_user /home/test_user/.kube

echo ""
echo "========================================="
echo "k3s cluster is running!"
echo "You can now use: kubectl apply -f deployment.yaml"
echo "========================================="
echo ""

# Start SSH server
echo "Starting SSH server..."
mkdir -p /run/sshd
rm -f /run/nologin
/usr/sbin/sshd

# Keep container running
tail -f /var/log/k3s.log
