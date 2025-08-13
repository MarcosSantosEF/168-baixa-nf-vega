from sharepoint_adapter import SharepointAdapter
from decouple import AutoConfig
import os

config = AutoConfig()


class GetNFSService:
    def __init__(self, sharepoint_adapter: SharepointAdapter):
        self.__sharepoint_adapter = sharepoint_adapter
       
        
    def get_nfs_sharepoint(self):
        self.__sharepoint_adapter.connect()
        list_name = config("list_name")
        return self.__sharepoint_adapter.get_data_list(list_name=list_name)   
    
    def download_xml(self, nf_id):
        os.makedirs("./temp/", exist_ok=True)
        local_path =  f"./temp/{nf_id}.xml"
        
        self.__sharepoint_adapter.dowloand_attachments(
            list_name=config("list_name"), 
            item_id=nf_id,
            local_path=local_path
            )
        return local_path
    
    
    

        
        
        
        