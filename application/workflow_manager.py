from datetime import datetime

# from status_process_logistica_adapter import StatusProcessLogisticaAdapter
from decouple import AutoConfig
from default_adapters import DatabaseAdapter, LoggerAdapter, SecretAdapter
from sharepoint_adapter import SharepointAdapter
from application.services import ExtractDataXmlService, GetNFSService, ProcessNFService

# import shuitil
config = AutoConfig()


def main(
    logger: LoggerAdapter,
    db_autom_adapter: DatabaseAdapter,
    secrets: SecretAdapter,
):
    processed_items = 0
    username = secrets.get_secret(vault="keepass", key="user", label="login_sharepoint")
    password = secrets.get_secret(
        vault="keepass", key="password", label="login_sharepoint"
    )
    sharepoint_adapter = SharepointAdapter(
        url_site=config("url_site"),
        username=username,
        password=password,
    )
    get_nfs_service = GetNFSService(sharepoint_adapter=sharepoint_adapter)
    process_nfs_service = ProcessNFService(db_autom_adapter=db_autom_adapter)

    nfs_list = get_nfs_service.get_nfs_sharepoint()

    if nfs_list:
        for nfs in nfs_list:
            if nfs["status"] == "PENDENTE":
                xml_path = get_nfs_service.download_xml(nf_id=nfs["ID"])
                nf_data = ExtractDataXmlService(db_autom_adapter=db_autom_adapter).read_xml(
                    xml_path=xml_path,
                    sharepoint_adapter=sharepoint_adapter,
                    nf_id=nfs["ID"],
                )
                if nf_data:
                    try:
                        process_nfs_service.process_nfs(
                            nf_data=nf_data,
                            #sharepoint_adapter=sharepoint_adapter,
                            nf_id=nfs["ID"],
                            file_path=xml_path
                        )
                        sharepoint_adapter.update_list_item(
                            list_name=config("list_name"),
                            item_id=nfs["ID"],
                            column_name="status",
                            new_value="PROCESSADO",
                        )
                        processed_items += 1
                    except Exception as e:
                        logger.log(
                            type_log="error",
                            task_name="main",
                            message=f"PE NÂO ENCONTRADO NO BANCO DE DADOS {nf_data['numero_doc_transp']} - {e}",
                        )
                        sharepoint_adapter.update_list_item(
                            list_name=config("list_name"),
                            item_id=nfs["ID"],
                            column_name="status",
                            new_value=f"ERRO {nf_data['numero_doc_transp']}",
                        )

    logger.update_exec(
            exec_status="Sucesso",
            exec_log="Execução realizada com sucesso",
            exec_end_date=datetime.now(),
            exec_update_date=datetime.now(),
            processed_items=processed_items,
        )