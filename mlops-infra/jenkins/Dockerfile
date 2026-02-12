FROM jenkins/jenkins:lts-jdk17

USER root

# Install system dependencies
RUN apt update && \
    apt -y install python3-apt && \
    apt -y install python3 && \
    apt -y install iputils-ping netcat-traditional && \
    apt -y install python3-pip && \
    apt -y install rsync && \
    apt -y install openssh-client && \
    apt -y install curl && \
    apt -y install gnupg && \
    apt -y install lsb-release

# Install Ansible
RUN pip install -U ansible==9.5.1 --break-system-packages

# Install Docker CLI
RUN curl -fsSL https://download.docker.com/linux/debian/gpg | gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg && \
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/debian $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null && \
    apt-get update && \
    apt-get install -y docker-ce-cli

# Install kubectl
RUN curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl" && \
    chmod +x kubectl && \
    mv kubectl /usr/local/bin/

# Create SSH directory
RUN mkdir -p /var/jenkins_home/.ssh && \
    chown -R jenkins:jenkins /var/jenkins_home/.ssh && \
    chmod 700 /var/jenkins_home/.ssh

USER jenkins

# Disable CSRF protection for API calls (for development/testing)
ENV JAVA_OPTS="-Djenkins.install.runSetupWizard=false -Dhudson.security.csrf.GlobalCrumbIssuerConfiguration.DISABLE_CSRF_PROTECTION=true"
