import ML
import ImageResize
import pandas as pd
import base64
import os
import socket
import tempfile
from socketserver import BaseRequestHandler,ThreadingTCPServer
import cv2
from skimage.measure import compare_ssim

class CompareImage():
    def compare_image(self, path_image1, path_image2):

        imageA = cv2.imread(path_image1)
        imageB = cv2.imread(path_image2)

        grayA = cv2.cvtColor(imageA, cv2.COLOR_BGR2GRAY)
        grayB = cv2.cvtColor(imageB, cv2.COLOR_BGR2GRAY)

        (score, diff) = compare_ssim(grayA, grayB, full=True)
        # print("SSIM: {}".format(score))
        return score
    
def getKeysByValue(dictOfElements, valueToFind):
    listOfItems = dictOfElements.items()
    for item  in listOfItems:
        if item[1] == valueToFind:
            listOfKey=item[0]
    return  listOfKey

def sort_by_value(d):
   items=d.items()
   backitems=[[v[1],v[0]] for v in items]
   backitems.sort()
   return [ backitems[i][1] for i in range(0,len(backitems))]

# Limits for data received from a client. The server has no authentication,
# so anyone who can reach the port can send data: cap the upload size and
# drop clients that stall, instead of buffering without limit.
MAX_IMAGE_BYTES = 10 * 1024 * 1024
RECV_TIMEOUT_SEC = 30


def receive_image(sock, max_bytes=MAX_IMAGE_BYTES, buf_size=10240):
    """Read until the client shuts down its side. Returns the bytes, or None
    if the upload is empty or larger than max_bytes."""
    data = bytearray()
    while True:
        chunk = sock.recv(buf_size)
        if not chunk:
            break
        data.extend(chunk)
        if len(data) > max_bytes:
            return None
    return bytes(data) if data else None


class Handler(BaseRequestHandler):
    def handle(self):
        address,pid = self.client_address
        print('%s connected!'%address)
        self.request.settimeout(RECV_TIMEOUT_SEC)
        try:
            imagebytes = receive_image(self.request)
        except socket.timeout:
            print('%s timed out'%address)
            return
        if imagebytes is None:
            print('%s sent no image or an image over %d bytes'%(address, MAX_IMAGE_BYTES))
            return
        # Each connection gets its own working directory, so concurrent
        # clients (ThreadingTCPServer) cannot overwrite each other's image.
        workdir = tempfile.mkdtemp(prefix='find_goods_')
        image_path = os.path.join(workdir, 'image.jpg')
        try:
            self.process(imagebytes, image_path, workdir)
        finally:
            for name in os.listdir(workdir):
                os.remove(os.path.join(workdir, name))
            os.rmdir(workdir)

    def process(self, imagebytes, image_path, workdir):
        while True:
                print('get it!')
                with open(image_path,'wb') as f:
                    f.write(imagebytes)
                MLResult = ML.AutoMlFunc(image_path)
                data={}
                for result in MLResult:
                    data.update({result.display_name:result.classification.score})
                MAX1=max(data["polo"],data["t_shirt"],data["sleeveless"],data["jacket"],data["stripe"])
                label1=getKeysByValue(data, MAX1)
                if(label1=="t_shirt"):
                    MAX2=max(data["nikelogo"],data["simplecolor"],data["mark"])
                    if(MAX2>=0.5):
                        label2=getKeysByValue(data, MAX2)
                        if(label2=="nikelogo"):
                            csvpath = ".\\csv\\tshirt_nike.csv"
                        else:
                            csvpath=".\\csv\\tshirt"+"_"+label2+".csv"
                    else:
                        csvpath = ".\\csv\\" + "tshirt.csv"
                elif(label1=="polo"):
                    MAX2 = max(data["long"], data["stripe"], data["simplecolor"])
                    if (MAX2 >= 0.2):
                        label2 = getKeysByValue(data, MAX2)
                        csvpath = ".\\csv\\" + label1 + "_" + label2 + ".csv"
                    else:
                        csvpath = ".\\csv\\" + label1 + ".csv"
                elif(label1=="stripe"):
                    if(data["long"]>=0.2):
                        csvpath = ".\\csv\\" + label1 + "_" + "long.csv"
                    else:
                        csvpath = ".\\csv\\" + label1 + ".csv"
                elif(label1=="jacket"):
                    #MAX2 = max(data["long"])
                    if (data["long"] >= 0.2):
                        csvpath = ".\\csv\\" + label1 + "_" + "long.csv"
                    else:
                        csvpath = ".\\csv\\" + label1 + ".csv"
                pf = pd.read_csv(csvpath)
                df = pd.DataFrame(pf)
                df['Score'] = 0
                compare_image = CompareImage()
                ImageResize.convertjpg(image_path, workdir)
                for index,row in pf.iterrows():
                    img_path=row["Imagepath"]
                    df.loc[index,"Score"]=compare_image.compare_image(image_path, img_path)
                df.sort_values(by=['Score'], ascending=False,inplace=True)
                for index,row in pf.iterrows():
                    if(index>29):
                        df.drop(index,axis=0,inplace=True)
                print (df['Imagepath'])            
                for i,imgpath in enumerate(df['Imagepath']):
                    global imgbyte
                    with open(imgpath,'rb') as img:
                        imgbyte = img.read()
                        img.close()
                    df.iloc[i,2] = base64.encodebytes(imgbyte).decode("utf-8")
                jsonData = df.to_json(orient='records', lines=False)
                self.request.sendall(jsonData.encode('UTF-8'))
                print('send it!')
                self.request.close
                print('close')
                print (MLResult)
                print (df['Product'])
                print (df['Score'])
                break

if __name__ == '__main__':
    # Set the address to listen on with FIND_GOODS_HOST (e.g. the LAN IP).
    # Defaults to localhost so the server is not exposed by accident.
    HOST = os.environ.get('FIND_GOODS_HOST', '127.0.0.1')
    PORT = int(os.environ.get('FIND_GOODS_PORT', '8787'))
    ADDR = (HOST,PORT)
    server = ThreadingTCPServer(ADDR,Handler) 
    print('listening')
    server.serve_forever() 


