{
  description = "Experiment 8: immutable QEMU microVM runner; writable state belongs to one project";
  inputs.microvm.url = "github:microvm-nix/microvm.nix/b3d2faec8b67921d5ddbd424c52bef040f5d17d7";
  inputs.nixpkgs.follows = "microvm/nixpkgs";
  outputs = { self, microvm, nixpkgs }: let
    system = "x86_64-linux";
    guest = nixpkgs.lib.nixosSystem {
      inherit system;
      modules = [ microvm.nixosModules.microvm ({ pkgs, lib, ... }: {
        system.stateVersion = "25.11";
        networking.hostName = "nix8";
        microvm = {
          hypervisor = "qemu";
          mem = 512;
          vcpu = 1;
          interfaces = []; # launcher adds just one isolated SLIRP segment
          shares = []; # never mount the lab store, host home, or sibling projects
          socket = "control.sock";
          volumes = [
            { image = "project.raw"; mountPoint = "/persist"; fsType = "ext4"; autoCreate = false; }
            { image = "tools.raw"; mountPoint = "/payload"; fsType = "ext4"; autoCreate = false; readOnly = true; }
          ];
        };
        # No default route, DNS, or general egress; only SSH from the lab. A loopback
        # reverse forward serves this VM's omp from the experiment's local model.
        networking.useDHCP = false;
        users.allowNoPasswordLogin = true; # intentionally no root/wheel login
        systemd.network.enable = true;
        systemd.network.networks."10-lab" = { matchConfig.Type = "ether"; address = [ "10.0.2.15/24" ]; };
        boot.kernelModules = [ "virtio_net" ];
        users.mutableUsers = false;
        users.users.bench = { isNormalUser = true; uid = 1000; home = "/persist/bench"; hashedPassword = "!"; };
        services.openssh = {
          enable = true;
          hostKeys = [{ path = "/persist/sshd/host"; type = "ed25519"; }];
          settings = { PasswordAuthentication = false; KbdInteractiveAuthentication = false; PermitRootLogin = "no"; AllowUsers = [ "bench" ]; AllowAgentForwarding = false; AllowTcpForwarding = "remote"; GatewayPorts = "no"; PermitListen = "127.0.0.1:28746"; X11Forwarding = false; };
        };
        programs.nix-ld = { enable = true; libraries = []; }; # upstream glibc-linked standalone omp
        environment.systemPackages = [ pkgs.gitMinimal pkgs.python3 pkgs.procps ];
        nix.enable = false;
        documentation.enable = false;
        services.getty.autologinUser = lib.mkForce null;
      }) ];
    };
  in {
    nixosConfigurations.nix8 = guest;
    packages.${system}.default = guest.config.microvm.declaredRunner;
  };
}
