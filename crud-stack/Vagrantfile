# -*- mode: ruby -*-
# vi: set ft=ruby :
#
# Vagrant configuration for the CRUD stack.
#
# Boots a single Ubuntu 24.04 (Noble) VM, provisions Docker via the shell
# script in scripts/provision.sh, and syncs this project into /vagrant so you
# can build and run the stack inside the VM.
#
#   vagrant up            # create + provision the VM
#   vagrant ssh           # shell into it
#   vagrant reload        # restart (e.g. to pick up a group change)
#   vagrant destroy -f    # delete the VM
#
# Inside the VM the project lives at /vagrant.

Vagrant.configure("2") do |config|
  config.vm.box = "spox/ubuntu-arm" ## bento/ubuntu-24.04 for windows/linux, spox/ubuntu-arm for Apple Silicon
  config.vm.hostname = "crud-stack"

  # Private host-only network — reach the app at http://192.168.56.20/
  config.vm.network "private_network", ip: "192.168.56.20"

  # Also forward ports to localhost for convenience.
  config.vm.network "forwarded_port", guest: 80,    host: 8080, auto_correct: true  # app
  config.vm.network "forwarded_port", guest: 15672, host: 15672, auto_correct: true # RabbitMQ UI

  config.vm.provider "virtualbox" do |vb|
    vb.name   = "crud-stack"
    vb.memory = 4096   # RabbitMQ + Postgres + builds want headroom
    vb.cpus   = 2
  end

  # Provision: install Docker + Compose plugin, add vagrant to docker group.
  config.vm.provision "shell", path: "scripts/provision.sh"

  # Friendly message after provisioning.
  config.vm.provision "shell", inline: <<-SHELL, run: "always"
    echo "-------------------------------------------------------------"
    echo " CRUD stack VM ready."
    echo "   Project dir (inside VM):  /vagrant"
    echo "   Compose:   cd /vagrant && docker compose up -d --build"
    echo "   Manual:    cd /vagrant && bash deploy/manual/up.sh"
    echo "   App URL:   http://192.168.56.20/   (or http://localhost:8080)"
    echo "   RabbitMQ:  http://192.168.56.20:15672"
    echo "-------------------------------------------------------------"
  SHELL
end
