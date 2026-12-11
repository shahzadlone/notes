#!/bin/bash
# Independent domains; explicit project-owned disks/net; never touch default network.
set -euo pipefail
[[ $(hostname) == bay-lab ]]; op=$1; stage=${2:-origin}; i=${3:-1}; [[ $stage =~ ^(origin|new)$ && $i =~ ^[0-9]+$ && $i -ge 1 && $i -le 50 ]]; cd /var/lib/bay7
export LIBVIRT_DEFAULT_URI=qemu:///system; name="bay7-$stage-$i"; dir=$PWD/$stage; mac=$(printf '52:54:00:77:07:%02x' "$i")
case $op in
setup)
  systemctl start libvirtd.service; cp --sparse=always /root/bay/base/disk.qcow2 origin/base.qcow2
  { echo "<network><name>bay-net7</name><bridge name='baybr7'/><ip address='10.77.7.1' netmask='255.255.255.0'><dhcp><range start='10.77.7.160' end='10.77.7.210'/>"; for j in $(seq 50); do printf "<host mac='52:54:00:77:07:%02x' name='bay7-%s' ip='10.77.7.%d'/>\n" "$j" "$j" "$((50+j))"; done; echo '</dhcp></ip></network>'; } > network.xml
  virsh net-define network.xml; virsh net-start bay-net7;;
define)
  mkdir -p "$dir"/{roots,nvram,domains}; [[ -f "$dir/disks/defradb$i.raw" ]]
  if [[ $stage == origin ]]; then qemu-img create -f qcow2 -F qcow2 -b ../base.qcow2 "$dir/roots/$i.qcow2"; cp /usr/share/OVMF/OVMF_VARS_4M.fd "$dir/nvram/$i.fd"; fi
  cat > "$dir/domains/$i.xml" <<XML
<domain type='kvm'><name>$name</name><memory unit='MiB'>${BAY_VM_MIB:-576}</memory><vcpu>1</vcpu><os><type arch='x86_64' machine='q35'>hvm</type><loader readonly='yes' type='pflash'>/usr/share/OVMF/OVMF_CODE_4M.fd</loader><nvram>$dir/nvram/$i.fd</nvram><boot dev='hd'/></os><features><acpi/><apic/></features><cpu mode='host-passthrough'/><devices><disk type='file' device='disk'><driver name='qemu' type='qcow2'/><source file='$dir/roots/$i.qcow2'/><target dev='vda' bus='virtio'/></disk><disk type='file' device='disk'><driver name='qemu' type='raw'/><source file='$dir/disks/defradb$i.raw'/><target dev='vdb' bus='virtio'/></disk><interface type='network'><mac address='$mac'/><source network='bay-net7'/><model type='virtio'/><port isolated='yes'/></interface><serial type='pty'/><console type='pty'/><memballoon model='virtio'/></devices></domain>
XML
  virsh define "$dir/domains/$i.xml";;
start) virsh start "$name";;
stop) virsh shutdown "$name"; timeout 60 bash -c 'while [[ $(virsh domstate "$1") != "shut off" ]]; do sleep 1; done' bash "$name";;
remove) virsh undefine "$name" --keep-nvram;;
cleanup) virsh net-destroy bay-net7; virsh net-undefine bay-net7;;
esac
