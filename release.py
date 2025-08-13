import requests
import os
import pathlib
from requests_toolbelt import MultipartEncoder
from mimetypes import MimeTypes
from decouple import config
import argparse

BASE_URL = "https://figueiredo.botcity.dev/api/v2/bot"


def get_access_info():
    """Obter ou realizar login no BotCity e retornar as informações de acesso."""
    print("Getting access info...")
    access = os.environ.get("ACCESS_LOGIN_BOTCITY")
    if not access:
        return botcity_login()
    print("Access info obtained!")
    return os.environ.get("ACCESS_LOGIN_BOTCITY"), os.environ.get(
        "ACCESS_ORGANIZATION_BOTCITY"
    )


def post_request(url, headers, data=None, json_data=None):
    """Enviar uma requisição POST ao servidor."""
    with requests.post(
        url, data=data, json=json_data, headers=headers, timeout=5
    ) as req:
        if not req.ok:
            try:
                message = req.json().get("message", req.text)
            except ValueError:
                message = req.text
            raise ValueError(
                f"Erro ao processar a solicitação. Servidor retornou {req.status_code}. {message}"
            )


def update(bot_id, new_version) -> None:
    """Executar a atualização no Maestro."""
    print("Updating bot...")
    filepath = "bot.zip"
    url = f"{BASE_URL}/upload/{bot_id}/version/{new_version}"
    access, organization = get_access_info()

    mime = MimeTypes()
    mime_type = mime.guess_type(filepath)[0]

    with open(filepath, "rb") as f:
        data = MultipartEncoder(
            fields={"file": (pathlib.Path(filepath).name, f, mime_type)}
        )
        headers = {
            "token": access,
            "organization": organization,
            "Content-Type": data.content_type,
        }
        post_request(url, headers, data=data)
    print("Bot updated!")


def deploy(bot_id, new_version) -> None:
    """Executar o deploy no Maestro."""
    print("Deploying bot...")
    url = BASE_URL
    access, organization = get_access_info()
    headers = {
        "Content-Type": "application/json",
        "token": access,
        "organization": organization,
    }
    data = {
        "organization": organization,
        "botId": bot_id,
        "version": new_version,
        "technology": "PYTHON",
        "command": None,
        "repositoryLabel": config("bot_group"),
    }
    post_request(url, headers, json_data=data)
    print("Bot deployed!")


def release(bot_id, new_version) -> None:
    """Executar o release no Maestro."""
    print("Releasing bot...")
    url = f"{BASE_URL}/release"
    access, organization = get_access_info()
    headers = {
        "Content-Type": "application/json",
        "token": access,
        "organization": organization,
    }
    data = {
        "botId": bot_id,
        "version": new_version,
    }
    post_request(url, headers, json_data=data)
    print("Bot released!")


def botcity_login():
    """Realizar login no BotCity e retornar o token e organização."""
    url = "https://figueiredo.botcity.dev/api/v2/workspace/login"
    headers = {"content-type": "application/json"}
    login = config("LOGIN")
    key = config("KEY")
    if login and key:
        data = {"login": login, "key": key}
        response = requests.post(url, headers=headers, json=data)
        response_data = response.json()
        os.environ["ACCESS_LOGIN_BOTCITY"] = response_data["accessToken"]
        os.environ["ACCESS_ORGANIZATION_BOTCITY"] = response_data["organizationLabel"]
        return response_data["accessToken"], response_data["organizationLabel"]
    else:
        raise Exception("LOGIN ou KEY não configurados")


def build_zip():
    """Compilar o bot."""
    print("Compilando o bot...")
    os.system("bash build.sh")
    print("Bot compilado com sucesso!")


def git_commit(new_version, commit):
    """Executar o git commit."""
    print("Comitando alterações no git...")
    os.system("git add .")
    os.system(f"git commit -m 'BotCity Release {new_version} - {commit}'")
    os.system("git push")
    print("Alterações comitadas com sucesso!")


def update_settings_version(version, new_version):
    """Atualizar o arquivo settings.ini com a nova versão."""
    print("Atualizando o arquivo settings.ini com a nova versão...")
    with open("settings.ini", "r") as f:
        settings = f.read()
    settings = settings.replace(f"version = {version}", f"version = {new_version}")
    with open("settings.ini", "w") as f:
        f.write(settings)
    print("Arquivo settings.ini atualizado com a nova versão!")


def release_bot(args):
    """Executar a sequência de deploy, update e release do bot."""
    bot_id = config("botcity_id")
    version = config("version")
    if bot_id == "None":
        raise Exception("BOTCITY_ID não configurado")
    new_version = str(round((float(version) + 0.1), 1))
    build_zip()
    deploy(bot_id, new_version)
    update(bot_id, new_version)
    release(bot_id, new_version)
    update_settings_version(version, new_version)
    git_commit(new_version, args.commit)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Release a bot via CLI.")
    parser.add_argument(
        "--commit", "-c", type=str, help="Commit changes", required=True
    )
    parser.add_argument("--bot_id", type=str, help="BotCity bot ID", default=None)
    parser.add_argument(
        "--version", type=str, help="Current version of the bot", default=None
    )

    args = parser.parse_args()

    if args.bot_id:
        os.environ["botcity_id"] = args.bot_id
    if args.version:
        os.environ["version"] = args.version

    release_bot(args)
