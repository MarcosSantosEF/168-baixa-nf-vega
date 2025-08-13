import os
import socket
from botcity.maestro import AutomationTaskFinishStatus, BotMaestroSDK
from main import run


def main():
    BotMaestroSDK.RAISE_NOT_CONNECTED = False
    maestro = BotMaestroSDK.from_sys_args()
    execution = maestro.get_execution()
    try:
        runner = maestro.get_task(execution.task_id).machine_id
    except Exception:
        runner = socket.gethostname()
    try:
        run(runner)
        final_status = AutomationTaskFinishStatus.SUCCESS
        final_message = "Tarefa concluída com sucesso."
    except Exception as erro:
        final_status = AutomationTaskFinishStatus.FAILED
        final_message = "Tarefa falhou."
        if os.path.exists("screenshot.png"):
            maestro.error(
                task_id=execution.task_id,
                exception=erro,
                screenshot="screenshot.png",
            )
        else:
            maestro.error(task_id=execution.task_id, exception=erro)
    maestro.finish_task(
        task_id=execution.task_id,
        status=final_status,
        message=final_message,
        processed_items=1,
        total_items=1,
    )


if __name__ == "__main__":
    main()
