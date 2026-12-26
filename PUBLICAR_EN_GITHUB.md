# Publicar SplitX en GitHub

El código ya está preparado para GitHub. Para publicarlo en una cuenta nueva, crea primero un repositorio **vacío** llamado `SplitX` en [github.com/new](https://github.com/new), en la cuenta `AlexDsoft`.

- Visibilidad: **Public** si quieres compartir la herramienta abiertamente.
- No marques las opciones de crear `README`, `.gitignore` o `LICENSE` desde GitHub, porque ya existen en el paquete.

Abre una terminal en la carpeta `SplitX` descomprimida, en la que se encuentran `README.md`, `LICENSE` e `instalar.sh`.

```bash
git init -b main
git add .
git commit -m "Publicar SplitX 1.2.3 con panel sin duplicados bajo GPL-3.0"
git remote add origin https://github.com/AlexDsoft/SplitX.git
git push -u origin main
```

GitHub te pedirá que tengas configurada la autenticación en tu equipo (por ejemplo, Git Credential Manager o GitHub CLI). No compartas contraseñas ni tokens dentro del chat. Si Git indica que falta tu identidad de autor, configúrala en tu ordenador antes del commit con `git config user.name` y `git config user.email`.

Cuando esté publicado, el repositorio estará en:

`https://github.com/AlexDsoft/SplitX`

La licencia `GPL-3.0-only` es detectada normalmente por GitHub a partir del fichero `LICENSE`. Para crear una versión descargable, puedes añadir una **Release** con el ZIP de SplitX desde la página de GitHub.
