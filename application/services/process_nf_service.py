import os

import requests
from decouple import AutoConfig
from default_adapters import DatabaseAdapter
from nfelib.nfe.bindings.v4_0.proc_nfe_v4_00 import NfeProc
from pdf_adapter import PdfAdapter
from status_process_logistica_adapter import StatusProcessLogisticaAdapter

from repositories import DBAutomRepository

config = AutoConfig()


class ProcessNFService:
    def __init__(self, db_autom_adapter: DatabaseAdapter):
        self.db_autom_repository = DBAutomRepository(db_autom_adapter)
        self.__status_process_logistica_adapter = StatusProcessLogisticaAdapter(
            embarcador="VEGA", db_adapter=db_autom_adapter
        )

    def __upload_to_protheus(self, file_path: str, nf_id: str):
        with open(file_path, "rb") as file:
            url = f"{config('url_filestash_protheus')}{nf_id}.xml"
            requests.post(url, data=file)

    def __upload_to_process_document(self, file_path: str, pe_number: str, nf_id: str):
        full_pe_number = self.db_autom_repository.get_full_pe_number(pe_number)
        print(full_pe_number)
        with open(file_path, "rb") as file:
            url = f"{config('url_filestash_documentos_aperam')}{full_pe_number}/notas/{full_pe_number}.pdf"
            print(url)
            response = requests.post(url, data=file)
            print(response.json())

    def __convert_to_pdf(self, file_path: str, nf_id: str, pe_number: str):
        nfe_proc = NfeProc.from_path(file_path)
        pdf_bytes = nfe_proc.to_pdf()
        with open(f"./temp/{nf_id}.pdf", "wb") as pdf_file:
            pdf_file.write(pdf_bytes)
            self.__upload_to_process_document(
                file_path=f"./temp/{nf_id}.pdf", pe_number=pe_number, nf_id=nf_id
            )
            
            
    def __insert_table_docs(self, transport: str):
        path = (
            rf"\\SGT-WEB\doc_processos_vega\{transport}\notas\{transport}.pdf"
        )
        self.db_autom_repository.insert_table_docs(transport=transport, path=path)

    def __merge_pdf(self, file_path: str, nf_id: str, pe_number: str):
        try:
            pdf_adapter = PdfAdapter()
            pdf_list = []
            url = f"{config('url_filestash_documentos_aperam_list')}{pe_number}/notas/"
            response = requests.get(url=url)
            json_data = response.json()
            if len(json_data["results"]) > 1:
                os.makedirs("./temp/merge", exist_ok=True)
                os.makedirs("./temp/merge/result", exist_ok=True)
                for arq in json_data["results"]:
                    url_download = f"{config('url_filestash_documentos_aperam')}{pe_number}/notas/{arq['name']}"
                    response = requests.get(url=url_download)
                    if response.status_code == 200:
                        url_remove = f"{config('url_filestash_documentos_aperam_remove')}{pe_number}/notas/{arq['name']}"
                        requests.post(url=url_remove)
                        with open(f"./temp/merge/{arq['name']}", "wb") as pdf_file:
                            pdf_file.write(response.content)
                            pdf_list.append(f"./temp/merge/{arq['name']}")
                pdf_adapter.merge_pdfs(pdf_list, f"./temp/merge/result/{nf_id}.pdf")
                self.__upload_to_process_document(
                    file_path=f"./temp/merge/result/{nf_id}.pdf",
                    pe_number=pe_number,
                    nf_id=pe_number,
                )
                self.__insert_table_docs(transport=pe_number)
                os.system("rm -rf ./temp/merge")
        except Exception as e:
            
            print(e)

    def process_nfs(self, nf_data: dict, file_path: str, nf_id: str):
        self.db_autom_repository.insert_data(dados_nfs=nf_data)
        self.__upload_to_protheus(file_path=file_path, nf_id=nf_id)
        print(nf_data)
        num_doc_transp = nf_data.get("numero_doc_transp")
        if num_doc_transp:
            pe_weight = self.db_autom_repository.get_pe_weight(pe_number=num_doc_transp)
            nf_weight = self.db_autom_repository.get_nf_weight(pe_number=num_doc_transp)
            nf_weight = nf_weight/1000
            self.__convert_to_pdf(file_path=file_path, nf_id=nf_id, pe_number=num_doc_transp)
            self.__merge_pdf(file_path=file_path, nf_id=num_doc_transp, pe_number=num_doc_transp)
            if pe_weight > nf_weight:
                faltam = pe_weight - nf_weight
                message = f"Faltam notas para o documento {num_doc_transp} {faltam}kg"  
                self.__status_process_logistica_adapter.update_status_process(
                        numero_doc_transp=num_doc_transp,
                        status=8,
                        etapa=13,
                        next_etapa=12,
                        msg=message,
                    )
            else:
                self.__status_process_logistica_adapter.update_status_process(
                    numero_doc_transp=num_doc_transp,
                    status=5,
                    etapa=13,
                    next_etapa=12,
                    msg="Nota Fiscal atualizada com sucesso",
                )
            self.__insert_table_docs(transport=num_doc_transp)
            os.system("rm -rf ./temp")
