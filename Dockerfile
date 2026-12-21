FROM python:3.12-slim

# Educational CTF lab environment - deliberately vulnerable by design.
RUN apt-get update && apt-get install -y --no-install-recommends \
    bash \
    gcc \
    libc6-dev \
    make \
    sudo \
    && rm -rf /var/lib/apt/lists/*

# Create low-privilege web user and target tally user for Stage 3
RUN useradd -m -s /bin/bash webuser && \
    useradd -m -s /bin/bash tally

WORKDIR /opt/etovucca

COPY app/ /opt/etovucca/app/

# Stage 4: Build intentionally vulnerable tally_audit binary
RUN make -C /opt/etovucca/app/src && \
    cp /opt/etovucca/app/src/tally_audit /usr/local/bin/tally_audit && \
    chown tally:tally /usr/local/bin/tally_audit && \
    chmod 4755 /usr/local/bin/tally_audit

# Permissions for Stage 2 & Stage 3 scripts
RUN chmod +x /opt/etovucca/app/cgi-bin/status.sh \
             /opt/etovucca/app/scripts/delegate_tally.sh && \
    echo "webuser ALL=(tally) NOPASSWD: /opt/etovucca/app/scripts/delegate_tally.sh" > /etc/sudoers.d/etovucca && \
    chmod 0440 /etc/sudoers.d/etovucca

# Place stage flags in isolated locations
RUN echo "FLAG{etovucca_stage2_cgi_injection}" > /home/webuser/stage2.flag && \
    chown webuser:webuser /home/webuser/stage2.flag && \
    chmod 0440 /home/webuser/stage2.flag && \
    echo "FLAG{etovucca_stage3_delegation}" > /home/tally/stage3.flag && \
    chown tally:tally /home/tally/stage3.flag && \
    chmod 0440 /home/tally/stage3.flag

USER webuser
EXPOSE 8080

CMD ["python3", "/opt/etovucca/app/web/server.py"]
