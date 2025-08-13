import traceback
from application import workflow_manager
from default_adapters import LoggerAdapter, DatabaseAdapter, SecretAdapter
from decouple import AutoConfig

config = AutoConfig()


def run(runner):
    secrets = SecretAdapter()
    db_autom_adapter = DatabaseAdapter(
        db_type="autom",
        user=secrets.get_secret(vault="keepass", key="user", label="db_autom"),
        password=secrets.get_secret(vault="keepass", key="password", label="db_autom"),
    )
    logger = LoggerAdapter(
        name=config("service_name"),
        runner=runner,
        environment=config("ENVIRONMENT", default="development"),
        bot_id=config("bot_id"),
        group=config("bot_group"),
        engine=db_autom_adapter.engine,
    )
    try:
        logger.start_exec()
        workflow_manager.main(
            logger=logger, db_autom_adapter=db_autom_adapter, secrets=secrets
        )
    except Exception as erro:
        logger.log(
            type_log="error",
            task_name="main",
            message=str(erro),
            traceback=traceback.format_exc(),
        )
        raise erro


if __name__ == "__main__":
    run(runner="teste")
