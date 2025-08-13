import re
import xml.etree.ElementTree as ET
from sharepoint_adapter import SharepointAdapter
from default_adapters import DatabaseAdapter
from repositories import DBAutomRepository
from decouple import AutoConfig

config = AutoConfig()

class ExtractDataXmlService:
    def __init__(self, db_autom_adapter: DatabaseAdapter):
        self.db_autom_repository = DBAutomRepository(db_autom_adapter)
    def read_xml(self, xml_path, sharepoint_adapter: SharepointAdapter, nf_id):
            print(xml_path)
            xml = ET.parse(xml_path)
            root = xml.getroot()
            namespace = {"nfe": "http://www.portalfiscal.inf.br/nfe"}
            value = root.find('.//nfe:vNF', namespace).text
            inf_cpl = root.find('.//nfe:infCpl', namespace).text
            nf_number = root.find('.//nfe:infNFe', namespace).attrib['Id']
            nf_kye = nf_number.replace('NFe', '')
            match = re.search(r'PEDIDOITEM\s+(\d+)\s+(\d+)', inf_cpl)
            if match:
                num1 = int(match.group(1)) 
                num2 = int(match.group(2)) 
                pedido_item = f"{num1}/{num2}"
            else:
                pedido_item = None
            if root.find('.//nfe:nVol', namespace) is None:
                lote = None
            else:
                lote = root.find('.//nfe:nVol', namespace).text
            numero_nota = root.find('.//nfe:ide/nfe:cNF', namespace).text
            dhEmi = root.find('.//nfe:dhEmi', namespace)
            data_emissao = dhEmi.text.split('T')[0]
            peso_bruto = root.find('.//nfe:transp/nfe:vol/nfe:pesoB', namespace)
            peso_bruto_valor = peso_bruto.text if peso_bruto is not None else None
            numero_doc_transp = self.db_autom_repository.get_doc_tranp_with_lote(lote, pedido_item, peso_bruto_valor)
            dados = {
                'nf_kye': nf_kye,
                'pedido_item': pedido_item if pedido_item else None,
                'numero_nota': numero_nota,
                'data_emissao': data_emissao,
                'peso_bruto': peso_bruto_valor,
                'valor': value,
                'lote': lote,
                'numero_doc_transp': numero_doc_transp
            }
            print(dados)
            return dados