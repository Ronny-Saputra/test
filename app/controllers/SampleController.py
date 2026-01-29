from app.utils.HttpResponseUtils import response_success, response_error
from app.generative import manager
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
from config.logger import logger

class output(BaseModel):
    output: dict = Field(description="The output of the model")

class SampleController:
    def __init__(self):
        self.parser = JsonOutputParser(pydantic_object=output)
        self.chain = manager.gemini_mini() | self.parser

    async def call(self, input:str):
        try:
            res = await self.chain.ainvoke(f"You are helpfull assistant, answer this : {input} \n Use this format instruction {self.parser.get_format_instructions()}")
            res = {"output": {"result": "test response"}}
            return response_success(res)
        except Exception as e:
            return response_error(e)

sampleController = SampleController()
