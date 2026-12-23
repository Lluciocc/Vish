{
  description = "Vish is a graphical editor for creating and managing Bash scripts using a node-based interface";

  inputs = {
    nixpkgs.url = "https://channels.nixos.org/nixpkgs-unstable/nixexprs.tar.zst";
  };

  outputs =
    { self, nixpkgs, ... }:
    let
      supportedSystems = [
        "aarch64-darwin"
        "aarch64-linux"
        "x86_64-darwin"
        "x86_64-linux"
      ];

      forAllSystems =
        systems: perSystemFlake:
        builtins.foldl' (
          acc: system:
          let
            inputs' = {
              pkgs = nixpkgs.legacyPackages.${system};
            };

            systemWrapper = _: set: { ${system} = set; };
          in
          acc // (builtins.mapAttrs systemWrapper (perSystemFlake inputs'))
        ) { } systems;

      vish =
        {
          makeWrapper,
          stdenv,
          lib,
          meson,
          ninja,
          python3,
          qt6,
        }:
        let
          python = python3.withPackages (
            python-pkgs:
            (with python-pkgs; [
              pyside6
              shiboken6
            ])
          );

          inherit (qt6)
            qtbase
            wrapQtAppsHook
            ;
        in
        stdenv.mkDerivation {
          pname = "vish";
          version = lib.fileContents ./VERSION;

          src = lib.fileset.toSource {
            root = ./.;
            fileset = lib.fileset.gitTracked ./.;
          };

          buildInputs = [
            makeWrapper
            meson
            ninja
            python
            qtbase
          ];

          nativeBuildInputs = [
            wrapQtAppsHook
          ];

          postInstall = ''
            makeWrapper '${lib.getExe python}' "$out/bin/vish" \
              --prefix QT_PLUGIN_PATH : "${qtbase}/${qtbase.qtPluginPrefix}" \
              --add-flag "$out/share/vish/main.py"
          '';

          meta = {
            description = "Graphical editor for creating and managing Bash scripts using a node-based interface";
            homepage = "https://github.com/Lluciocc/Vish";
            license = lib.licenses.gpl3;
            mainProgram = "vish";
            platforms = supportedSystems;
          };
        };
    in
    {
      overlays.default = _: prev: {
        vish = self.packages.${prev.stdenv.hostPlatform.system}.vish;
      };
    }
    // forAllSystems supportedSystems (
      { pkgs, ... }:
      let
        package = pkgs.callPackage vish { };
        shell = pkgs.mkShell {
          buildInputs = with pkgs; [
            python3Packages.virtualenv
            python3Packages.pyside6
            python3Packages.shiboken6
            qt6.qtbase
          ];
          shellHook = ''
            export QT_PLUGIN_PATH="${pkgs.qt6.qtbase}/${pkgs.qt6.qtbase.qtPluginPrefix}":$QT_PLUGIN_PATH
          '';
        };
      in
      {
        packages.vish = package;
        packages.default = package;

        devShells.default = shell;
      }
    );
}
