from default_adapters import DatabaseAdapter
from datetime import datetime


class DBAutomRepository:
    def __init__(self, db_adapter: DatabaseAdapter):
        self.db_adapter = db_adapter
        
        
    def insert_data(self, dados_nfs: dict):
            date_now = datetime.now()
            data_emissao = datetime.strptime(dados_nfs.get("data_emissao"), "%Y-%m-%d")
            query = """
            INSERT INTO vega.dados_nfs (numero_doc_transp, numero_nf, data_emissao, valor, chave, data_criacao, data_atualizacao, sec_user_id, peso_bruto, lote_bobina )
            VALUES (:numero_doc_transp, :numero_nf, :data_emissao, :valor, :chave, :data_criacao, :data_atualizacao, :sec_user_id, :peso_bruto, :lote_bobina) ON CONFLICT (chave) DO NOTHING
            """
            self.db_adapter.execute(query, {
                "numero_doc_transp" :dados_nfs.get("numero_doc_transp"),
                "numero_nf": dados_nfs.get("numero_nota"),
                "data_emissao": data_emissao,
                "valor": dados_nfs.get("valor"),
                "chave": dados_nfs.get("nf_kye"),
                "data_criacao": date_now,
                "data_atualizacao": date_now, 
                "sec_user_id": 'user_autom',
                "peso_bruto": dados_nfs.get("peso_bruto"),
                "lote_bobina": dados_nfs.get("lote")
            })
    
    def get_full_pe_number(self, pe_number):
        query = """
            select numero_doc_transp 
            from vega.dados_doc_transporte 
            where numero_doc_transp like :pe_number
            """
        return self.db_adapter.execute(query, {"pe_number": f"%{pe_number}%"})
    
    def get_pe_weight(self, pe_number):
        query = """
            select peso_bruto 
            from vega.dados_doc_transporte 
            where numero_doc_transp = :pe_number
            """
        return self.db_adapter.execute(query, {"pe_number": pe_number})
    
    def get_nf_weight(self, pe_number):
        query = """
            select sum(peso_bruto::float) as peso_bruto
            from vega.dados_nfs 
            where numero_doc_transp = :pe_number
            """
        return self.db_adapter.execute(query, {"pe_number": pe_number})
    
    
    def insert_table_docs(self, transport: str, path: str):
        query = """
        INSERT INTO vega.documentos_processo
        (numero_doc_transp, nome, caminho, tipo_arquivo, extencao_arquivo, data_criacao, data_atualizacao, ativo, sec_users_id) 
        VALUES
        (:doc_transp, :doc_transp, :caminho, 'notas', 'pdf', :date_now, :date_now, true, 'user_autom');
        """
        return self.db_adapter.execute(
            query,
            {"doc_transp": transport, "caminho": path, "date_now": datetime.now()},
        )
    
    def get_doc_tranp_with_lote(self, lote, pedido_item, peso_bruto):
        query = """
        select
            numero_doc_transp 
        from
            vega.dados_bobinas db
        where
            ov_item  = :pedido_item
            and peso_bruto = :peso_bruto
            AND numero_doc_transp NOT IN (
                'AC','AL','AP','AM','BA','CE','DF','ES','GO','MA','MT','MS',
                'MG','PA','PB','PR','PE','PI','RJ','RN','RS','RO','RR','SC',
                'SP','SE','TO'
            )
            or lote = :lote
            and peso_bruto = :peso_bruto
            AND numero_doc_transp NOT IN (
                'AC','AL','AP','AM','BA','CE','DF','ES','GO','MA','MT','MS',
                'MG','PA','PB','PR','PE','PI','RJ','RN','RS','RO','RR','SC',
                'SP','SE','TO'
            )
            order by id desc
            limit 1
        """
        return self.db_adapter.execute(query, {"lote": lote, "pedido_item": pedido_item, "peso_bruto": peso_bruto})


        