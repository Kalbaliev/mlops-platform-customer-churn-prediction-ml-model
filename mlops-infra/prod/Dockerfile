FROM ubuntu:22.04

# Prevent interactive prompts during installation
ENV DEBIAN_FRONTEND=noninteractive

# Install dependencies
RUN apt-get update && apt-get install -y \
    curl \
    vim \
    iptables \
    ca-certificates \
    wget \
    openssh-server \
    sudo \
    && rm -rf /var/lib/apt/lists/*

# Download k3s binary for the correct architecture
RUN ARCH=$(dpkg --print-architecture) && \
    if [ "$ARCH" = "amd64" ]; then K3S_ARCH="amd64"; \
    elif [ "$ARCH" = "arm64" ]; then K3S_ARCH="arm64"; \
    else K3S_ARCH="amd64"; fi && \
    echo "Downloading k3s for architecture: $K3S_ARCH" && \
    curl -sfL https://github.com/k3s-io/k3s/releases/download/v1.28.5%2Bk3s1/k3s-$K3S_ARCH -o /usr/local/bin/k3s && \
    chmod +x /usr/local/bin/k3s && \
    ln -s /usr/local/bin/k3s /usr/local/bin/kubectl

# Create necessary directories
RUN mkdir -p /root/.kube /var/lib/rancher/k3s

# Create user for SSH access
RUN useradd -m -s /bin/bash prod_user && \
    echo "prod_user:prod2024" | chpasswd && \
    usermod -aG sudo prod_user && \
    echo "%sudo ALL=(ALL) NOPASSWD: ALL" >> /etc/sudoers

# Configure SSH
RUN mkdir -p /run/sshd && \
    sed -i 's/#PasswordAuthentication yes/PasswordAuthentication yes/' /etc/ssh/sshd_config && \
    sed -i 's/#PermitRootLogin prohibit-password/PermitRootLogin no/' /etc/ssh/sshd_config && \
    ssh-keygen -A

# Copy entrypoint script
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Expose SSH and Kubernetes API ports
EXPOSE 22 6443

ENTRYPOINT ["/entrypoint.sh"]
