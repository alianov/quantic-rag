#!/bin/sh
# Install before Docker starts; only host root/model bridge may reach identity.
set -eu

guard() {
    tables=$1
    restore=$2
    address=$3
    if ! rules=$("$tables" --wait 10 -S DOCKER-USER 2>/dev/null); then
        "$tables" --wait 10 -N DOCKER-USER
        rules=
    fi
    forwarding=$("$tables" --wait 10 -S FORWARD)
    outgoing=$("$tables" --wait 10 -S OUTPUT)
    # --noflush preserves other chains. This transaction replaces only our
    # chain and moves its jump ahead of existing Docker/user ACCEPT rules.
    {
        printf '%s\n' '*filter' ':QUANTIC-METADATA - [0:0]' ':QUANTIC-METADATA-HOST - [0:0]'
        printf '%s\n' "-A QUANTIC-METADATA -i br-quantic-ai -d $address -j RETURN"
        # GCE also hosts upstream DNS here; Docker's resolver needs both.
        printf '%s\n' "-A QUANTIC-METADATA -d $address -p udp --dport 53 -j RETURN"
        printf '%s\n' "-A QUANTIC-METADATA -d $address -p tcp --dport 53 -j RETURN"
        printf '%s\n' "-A QUANTIC-METADATA -d $address -j REJECT"
        # Local unprivileged services must not gain the VM's model identity.
        # Forwarded container traffic does not traverse host OUTPUT.
        printf '%s\n' '-A QUANTIC-METADATA-HOST -m owner --uid-owner 0 -j RETURN'
        printf '%s\n' "-A QUANTIC-METADATA-HOST -d $address -p tcp --dport 80 -j REJECT"
        printf '%s\n' "-A QUANTIC-METADATA-HOST -d $address -p tcp --dport 443 -j REJECT"
        printf '%s\n' "$rules" | while IFS= read -r rule; do
            if [ "$rule" = '-A DOCKER-USER -j QUANTIC-METADATA' ]; then
                printf '%s\n' '-D DOCKER-USER -j QUANTIC-METADATA'
            fi
        done
        printf '%s\n' "$forwarding" | while IFS= read -r rule; do
            if [ "$rule" = '-A FORWARD -j DOCKER-USER' ]; then
                printf '%s\n' '-D FORWARD -j DOCKER-USER'
            fi
        done
        printf '%s\n' "$outgoing" | while IFS= read -r rule; do
            if [ "$rule" = '-A OUTPUT -j QUANTIC-METADATA-HOST' ]; then
                printf '%s\n' '-D OUTPUT -j QUANTIC-METADATA-HOST'
            fi
        done
        printf '%s\n' '-I DOCKER-USER 1 -j QUANTIC-METADATA' '-I FORWARD 1 -j DOCKER-USER' \
            '-I OUTPUT 1 -j QUANTIC-METADATA-HOST' COMMIT
    } | "$restore" --wait 10 --noflush
    "$tables" --wait 10 -C FORWARD -j DOCKER-USER
    "$tables" --wait 10 -C DOCKER-USER -j QUANTIC-METADATA
    "$tables" --wait 10 -C OUTPUT -j QUANTIC-METADATA-HOST
}

guard iptables iptables-restore 169.254.169.254/32
# Any enabled IPv6 interface (including future-interface defaults) requires a
# working IPv6 guard. A missing/broken sysctl or ip6tables fails the service.
ipv6=$(sysctl -a -r '^net\.ipv6\.conf\..*\.disable_ipv6$')
if printf '%s\n' "$ipv6" | grep -Eq '= 0$'; then
    guard ip6tables ip6tables-restore fd20:ce::254/128
fi
