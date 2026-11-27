# configuring environment
# filepaths will be different for your local machine
import sys
import os
sys.path.append("/home/ultra/ExedeusMKWII/pynoko/build") # path to pynoko .so
os.environ["KINOKO_FILESYSTEM_ROOT"] = "/home/ultra/ExedeusMKWII/Kinoko/out" # path for locating race data

import cv2 # for displaying images
import pynoko

import time
import random

from sortedcontainers import SortedList

# sorting characters and vehicles by weight class
# miis not added currently

lightCharacters = [pynoko.Character.Baby_Mario, pynoko.Character.Baby_Luigi, pynoko.Character.Baby_Peach, pynoko.Character.Baby_Daisy,
                   pynoko.Character.Toad, pynoko.Character.Dry_Bones, pynoko.Character.Toadette, pynoko.Character.Koopa_Troopa]
mediumCharacters = [pynoko.Character.Mario, pynoko.Character.Luigi, pynoko.Character.Yoshi, pynoko.Character.Daisy, pynoko.Character.Peach,
                    pynoko.Character.Birdo, pynoko.Character.Diddy_Kong, pynoko.Character.Bowser_Jr]
heavyCharacters = [pynoko.Character.Waluigi, pynoko.Character.Bowser, pynoko.Character.Donkey_Kong, pynoko.Character.Wario, pynoko.Character.King_Boo,
                   pynoko.Character.Dry_Bowser, pynoko.Character.Funky_Kong, pynoko.Character.Rosalina]

lightVehicles = [pynoko.Vehicle.Standard_Kart_S, pynoko.Vehicle.Baby_Booster, pynoko.Vehicle.Mini_Beast, pynoko.Vehicle.Cheep_Charger, pynoko.Vehicle.Tiny_Titan,
                 pynoko.Vehicle.Blue_Falcon, pynoko.Vehicle.Standard_Bike_S, pynoko.Vehicle.Bullet_Bike, pynoko.Vehicle.Bit_Bike, pynoko.Vehicle.Quacker,
                 pynoko.Vehicle.Magikruiser, pynoko.Vehicle.Jet_Bubble]
mediumVehicles = [pynoko.Vehicle.Standard_Kart_M, pynoko.Vehicle.Classic_Dragster, pynoko.Vehicle.Wild_Wing, pynoko.Vehicle.Super_Blooper, pynoko.Vehicle.Daytripper,
                  pynoko.Vehicle.Sprinter, pynoko.Vehicle.Standard_Bike_M, pynoko.Vehicle.Mach_Bike, pynoko.Vehicle.Sugarscoot, pynoko.Vehicle.Zip_Zip,
                  pynoko.Vehicle.Sneakster, pynoko.Vehicle.Dolphin_Dasher]
heavyVehicles = [pynoko.Vehicle.Standard_Kart_L, pynoko.Vehicle.Offroader, pynoko.Vehicle.Flame_Flyer, pynoko.Vehicle.Piranha_Prowler, pynoko.Vehicle.Jetsetter,
                 pynoko.Vehicle.Honeycoupe, pynoko.Vehicle.Standard_Bike_L, pynoko.Vehicle.Flame_Runner, pynoko.Vehicle.Wario_Bike, pynoko.Vehicle.Shooting_Star,
                 pynoko.Vehicle.Spear, pynoko.Vehicle.Phantom]

# class storing a node on the game tree
class Node:

    def __init__(self, string, completion, isWin, key):
        self.string = string
        self.completion = completion-1.0
        self.completion = self.getWeightedCompletion()
        self.isWin = isWin
        self.key = key
    
    # comparators to allow easy sorting by sortedcontainers
    def __eq__(self, other):
        return self.completion == other.completion
    
    def __ne__(self, other):
        return self.completion != other.completion

    def __le__(self, other):
        return self.completion <= other.completion
    
    def __lt__(self, other):
        return self.completion < other.completion
    
    def __ge__(self, other):
        return self.completion >= other.completion
    
    def __gt__(self, other):
        return self.completion > other.completion

    # returns children of the node by simulating new time trials
    def getChildren(self, mkw, buttons, frames):
        childList = []
        for i in range(0, 15):
            iString = ""
            if i < 10:
                iString = "0" + str(i)
            else:
                iString = str(i)

            mkw.reset()
            childString = self.string + (iString*frames)
            isWin = False
            for frame in range(0, len(self.string)//2 + frames):
                # full faith in chat for this fix, well beyond my scope of experience with kinoko
                # fucking ridiculous that it caught this bug and resolved it
                # ai getting too good holy
                if frame != 171:
                    isWin = doTick(mkw, buttons, getX(childString, frame))
                else:
                    isWin = doTick(mkw, 0, 7)
                if isWin:
                    childString = childString[:frame*2]
                    break
            
            childList.append(Node(childString, mkw.raceCompletion(), isWin, getKey(mkw, 100)))
        
        return childList
    
    def getWeightedCompletion(self):
        return -1.0 if self.completion < 0 else (self.completion*self.completion)/max(self.getTime(), 2)
    
    def getTime(self):
        return (len(self.string) // 2) - 172 - 340

class GreedyNode:

    def __init__(self, string, completion, isWin, isTrick, isWheelie, isItem):
        self.string = string
        self.completion = completion
        self.isWin = isWin
        self.isTrick = isTrick
        self.isWheelie = isWheelie
        self.isItem = isItem
    
    # only one I need lol
    def __gt__(self, other):
        return self.completion > other.completion

    # a lot of nodes gonna be generated heart
    # 20k in fact
    def getChildren(self, mkw, buttons, tricks):
        childList = []
        
        trueButtons = [button for button in buttons]
        if not self.isItem:
            for i in range(len(trueButtons)-1, -1, -1):
                if trueButtons[i] & pynoko.KPAD_BUTTON_ITEM != 0:
                    del trueButtons[i]

        trueTricks = [trick for trick in tricks]
        if not self.isTrick:
            trueTricks.remove(pynoko.Trick.Right.value)
            trueTricks.remove(pynoko.Trick.Left.value)
            if self.isWheelie:
                trueTricks.remove(pynoko.Trick.Up.value)
            else:
                trueTricks.remove(pynoko.Trick.Down.value)
        
        for stickX in range(0, 15):
            for stickY in range(7, 8):
                for button in trueButtons:
                    for trick in trueTricks:

                        inputString = f"{stickX:02d}{stickY:02d}{button:02d}{trick:01d}"
                        childString = self.string + inputString

                        mkw.reset()
                        isWin = False
                        for frame in range(0, len(childString)//7):
                            frameString = childString[frame*7:frame*7+7]
                            if frame != 171:
                                isWin = doGreedyTick(mkw, int(frameString[0:2]), int(frameString[2:4]), int(frameString[4:6]), pynoko.Trick(int(frameString[6])))
                            else:
                                isWin = doGreedyTick(mkw, 7, 7, pynoko.buttonInput([]), pynoko.Trick.NoTrick)

                            if isWin:
                                break

                        status = mkw.kartObjectProxy().status()
                        isTrick = status.onBit(pynoko.Status.Trickable)
                        isWheelie = status.onBit(pynoko.Status.Wheelie)

                        isNotCountdown = mkw.raceManager().stage() != pynoko.RaceManager.Stage.Countdown
                        hasItem = mkw.itemDirector().itemInventory(mkw.raceManager().player().jugemId()).id() != pynoko.ItemId.NONE
                        isItem = isNotCountdown and hasItem

                        childList.append(GreedyNode(childString, mkw.raceCompletion(), isWin, isTrick, isWheelie, isItem))
        
        return childList

def doGreedyTick(mkw, stickX, stickY, button, trick):
    mkw.setInput(button, stickX, stickY, pynoko.Trick)
    mkw.calc()
    return (mkw.raceCompletion() > 4.0)

def getX(string, frame):
    strIndex = frame*2
    return int(string[strIndex:strIndex+2])

def getKey(mkw, crop):
    pos = mkw.kartObjectProxy().pos()
    return (int(mkw.raceCompletion()), crop*round(pos.x/crop), crop*round(pos.y/crop), crop*round(pos.z/crop))

# does a frame and then returns whether or not the race is finished
def doTick(mkw, buttons, x):
    mkw.setInput(buttons, x, 7, pynoko.Trick.NoTrick)
    mkw.calc()
    return (mkw.raceCompletion() > 4.0)

def removeAboveTime(nodeList, maxTime):
    for i in range(len(nodeList)-1, -1, -1):
        if nodeList[i].getTime() >= maxTime:
            nodeList.pop(i)

def allCombinations():
    with open("files/log.txt", 'w') as file:
        file.write("LOG START\n")

    mkw = pynoko.KHostSystem()
    
    # not all right now
    courses = [pynoko.Course.Luigi_Circuit]#list(pynoko.Course)
    characters = [pynoko.Character.Funky_Kong]#list(pynoko.Character)
    vehicles = [pynoko.Vehicle.Flame_Runner]#list(pynoko.Vehicle)
    autos = [False]#[True, False]

    mkw.configureTimeTrial(courses[0], characters[0], vehicles[0], autos[0])
    mkw.init()

    for course in courses:
        for character in characters:
            for vehicle in vehicles:
                for isAuto in autos:
                    if character in lightCharacters and vehicle in lightVehicles:
                        greedy(mkw, course, character, vehicle, isAuto)
                    elif character in mediumCharacters and vehicle in mediumVehicles:
                        greedy(mkw, course, character, vehicle, isAuto)
                    elif character in heavyCharacters and vehicle in heavyVehicles:
                        greedy(mkw, course, character, vehicle, isAuto)

def greedy(mkw, course, character, vehicle, isAuto):

    # too lazy for enums
    buttons = [i for i in range(0, 15)]
    tricks = [i for i in range(0, 5)]

    mkw.configureTimeTrial(course, character, vehicle, isAuto)
    mkw.reset()

    node = GreedyNode("0707000"*172, mkw.raceCompletion(), False, False, False, False)

    startTime = time.perf_counter()
    lastLogTime = time.perf_counter()
    
    unsolved = True

    frame = 0

    while unsolved:

        frame += 1

        if (time.perf_counter() - lastLogTime) > 60:
            lastLogTime = time.perf_counter()
            durationTime = time.perf_counter() - startTime
            adjustmentTime = durationTime - int(durationTime/60)*60
            lastLogTime -= adjustmentTime

            logString = f"Duration: {durationTime:.3f}, Completion: {mkw.raceCompletion():.3f}, Frame: {frame}, Input: {node.string[-7:]}\n"
            print(logString)
            with open("files/log.txt", 'a') as file:
                file.write(logString)
        
        childNodes = node.getChildren(mkw, buttons, tricks)

        node = childNodes[random.randint(0, len(childNodes)-1)]
        for child in childNodes:
            if child.isWin:
                with open("files/greedy/lc.txt", 'w') as file:
                    file.write(vehicleString + child.string[172*7:])
                unsolved = False
                break

            if child > node:
                node = child

def test1(mkw, course, character, vehicle, isAuto):
    vehicleString = str(course) + " " + str(character) + " " + str(vehicle) + " " + str(isAuto)
    print(vehicleString)
    
    mkw.configureTimeTrial(course, character, vehicle, isAuto)
    mkw.reset()
    # always accelerate
    buttons = pynoko.buttonInput([pynoko.KPAD_BUTTON_A])
    
    nodeList = SortedList()
    baseNode = Node("07"*172 + ("07"*380), mkw.raceCompletion(), False, getKey(mkw, 100))
    nodeList.add(baseNode)
    
    visitedNodes = dict()
    visitedNodes[baseNode.key] = baseNode.getTime()

    maxTime = 60000 # 1000 seconds

    startTime = time.perf_counter()
    lastLogTime = time.perf_counter()

    while nodeList:
        currentNode = nodeList.pop()

        # logging every minute
        if (time.perf_counter() - lastLogTime) > 60:
            lastLogTime = time.perf_counter()
            durationTime = time.perf_counter() - startTime
            adjustmentTime = durationTime - int(durationTime/60)*60
            lastLogTime -= adjustmentTime

            logString = f"Duration: {durationTime:.3f}, Completion: {mkw.raceCompletion():.3f}, Node Weight: {currentNode.completion*100000:.3f} List Size: {len(nodeList)}\n"
            print(logString)
            with open("files/log.txt", 'a') as file:
                file.write(logString)

        otherTime = visitedNodes.get(currentNode.key)
        if otherTime is not None and currentNode.getTime() > otherTime:
            continue

        childNodes = currentNode.getChildren(mkw, buttons, 16)
        for child in childNodes:
            if maxTime <= child.getTime():
                continue

            otherTime = visitedNodes.get(child.key)
            if otherTime is not None and otherTime <= child.getTime():
                continue

            visitedNodes[child.key] = child.getTime()

            if child.isWin:

                with open("files/greedy/lc.txt", 'w') as file:
                    file.write(vehicleString + child.string[172*2:])

                maxTime = child.getTime()
                removeAboveTime(nodeList, maxTime)

                logString = f"Solution Found, Time: {child.getTime()/60:.3f}, Duration: {durationTime:.3f}, List Size: {len(nodeList)}\n"
                print(logString)
                with open("files/log.txt", 'a') as file:
                    file.write(logString)

                continue

            nodeList.add(child)

    print("Completed")

def playback(node):
    mkw = pynoko.KHostSystem()
    mkw.configureTimeTrial(pynoko.Course.Luigi_Circuit, pynoko.Character.Funky_Kong, pynoko.Vehicle.Flame_Runner, True)
    mkw.init()

    for frame in range(0, 1200):
        if mkw.raceManager().stage() == pynoko.RaceManager.Stage.Intro:
            mkw.setInput(0, 7, 7, pynoko.Trick.NoTrick)
        elif mkw.raceManager().stage() == pynoko.RaceManager.Stage.Race:
            mkw.setInput(1, 7, 7, pynoko.Trick.NoTrick)
        else:
            mkw.setInput(*node.getInputAt(frame))

        mkw.calc()
        mkw.draw()

        cv2.imshow("mkw", mkw.getFrame()[:, :, 2::-1])
        cv2.waitKey(1)
    
    mkw.reset()

# Frames 0-171 Intro
# Frames 172-411 Countdown
# Frame 412-end Race

# 900 possible inputs per frame during countdown
# 240 frames during countdown
# Search space is 900^240, crazy work

class StartNode():

    def __init__(self, initInput):
        # start: inclusive, end: not inclusive
        self.splitPoints = [172, 412]
        self.inputs = [initInput]

    def clone(self):
        cloneNode = StartNode(None)
        cloneNode.splitPoints = self.splitPoints.copy()
        cloneNode.inputs = self.inputs.copy()
        return cloneNode

    def splitAtMiddle(self, newInput, isInputBefore, startIndex=0):
        if self.splitPoints[startIndex+1] == self.splitPoints[startIndex]+1:
            return False
        middlePoint = (self.splitPoints[startIndex+1]-self.splitPoints[startIndex])//2 + self.splitPoints[startIndex]
        for i in range(0, len(self.splitPoints)):
            if self.splitPoints[i] > middlePoint:
                self.splitPoints.insert(i, middlePoint)
                if isInputBefore:
                    self.inputs.insert(i-1, newInput)
                    if self.inputs[i] == newInput:
                        return False
                else:
                    self.inputs.insert(i, newInput)
                    if self.inputs[i-1] == newInput:
                        return False

                return True
    
    def getAllDescendants(self, allInputs):
        allNodes = []
        for startIndex in range(0, len(self.splitPoints)-1):
            for isInputBefore in (True, False):
                for newInput in allInputs:
                    node = self.clone()
                    isUnique = node.splitAtMiddle(newInput, isInputBefore, startIndex)
                    if isUnique:
                        allNodes.append(node)

        return allNodes

    def getInputAt(self, frame):
        for i in range(0, len(self.splitPoints)):
            if self.splitPoints[i] > frame:
                return self.inputs[i-1]

    def testCompletion(self, mkw):
        mkw.reset()
        for frame in range(0, 432):
            if mkw.raceManager().stage() == pynoko.RaceManager.Stage.Intro:
                mkw.setInput(0, 7, 7, pynoko.Trick.NoTrick)
            elif mkw.raceManager().stage() == pynoko.RaceManager.Stage.Race:
                mkw.setInput(1, 7, 7, pynoko.Trick.Up)
            else:
                mkw.setInput(*self.getInputAt(frame))
            mkw.calc()
        return mkw.raceCompletion()
    
    def __repr__(self):
        return f"Split Points: {self.splitPoints}, Inputs: {self.inputs}"

    def __str__(self):
        returnString = "0707000"*172
        for frame in range(172, 412):
            inputTuple = self.getInputAt(frame)
            returnString += f"{inputTuple[1]:02d}{inputTuple[2]:02d}{inputTuple[0]:02d}{inputTuple[3].value:01d}"
        returnString += "0707011"*20
        return returnString

class RaceNode():

    def __init__(self, initInput):
        # start: inclusive, end: not inclusive
        self.splitPoints = [412, 100000]
        self.inputs = [initInput]

    def clone(self):
        cloneNode = RaceNode(None)
        cloneNode.splitPoints = self.splitPoints.copy()
        cloneNode.inputs = self.inputs.copy()
        return cloneNode

    def cutAtFrame(self, frame):
        for i in range(len(self.splitPoints)-1, 0, -1):
            if self.splitPoints[i-1] > frame:
                del self.splitPoints[i]
                del self.inputs[-1]
            else:
                self.splitPoints[i] = frame + 1
                break

    def splitAtMiddle(self, newInput, isInputBefore, startIndex=0):
        if self.splitPoints[startIndex+1] == self.splitPoints[startIndex]+1:
            return False
        middlePoint = (self.splitPoints[startIndex+1]-self.splitPoints[startIndex])//2 + self.splitPoints[startIndex]
        for i in range(0, len(self.splitPoints)):
            if self.splitPoints[i] > middlePoint:
                self.splitPoints.insert(i, middlePoint)
                if isInputBefore:
                    self.inputs.insert(i-1, newInput)
                    if self.inputs[i] == newInput:
                        return False
                else:
                    self.inputs.insert(i, newInput)
                    if self.inputs[i-1] == newInput:
                        return False

                return True
    
    def getAllDescendants(self, allInputs):
        allNodes = []
        for startIndex in range(0, len(self.splitPoints)-1):
            for isInputBefore in (True, False):
                for newInput in allInputs:
                    node = self.clone()
                    isUnique = node.splitAtMiddle(newInput, isInputBefore, startIndex)
                    if isUnique:
                        allNodes.append(node)

        return allNodes

    def getInputAt(self, frame):
        for i in range(0, len(self.splitPoints)):
            if self.splitPoints[i] > frame:
                return self.inputs[i-1]

    def testCompletion(self, mkw, start):
        mkw.reset()
        for frame in range(0, 412):
            if mkw.raceManager().stage() == pynoko.RaceManager.Stage.Intro:
                mkw.setInput(0, 7, 7, pynoko.Trick.NoTrick)
            else:
                mkw.setInput(*start.getInputAt(frame))
            mkw.calc()
        for frame in range(412, self.splitPoints[-1]):
            if mkw.raceManager().stage() == pynoko.RaceManager.Stage.FinishGlobal:
                # time based scoring
                self.cutAtFrame(frame)
                return True, frame
            mkw.setInput(*self.getInputAt(frame))
            mkw.calc()
        
        # completion based scoring
        return False, mkw.raceCompletion()
    
    def __repr__(self):
        return f"Split Points: {self.splitPoints}, Inputs: {self.inputs}"

    def __str__(self, start):
        returnString = str(start)
        for frame in range(412, self.splitPoints[-1]):
            inputTuple = self.getInputAt(frame)
            returnString += f"{inputTuple[1]:02d}{inputTuple[2]:02d}{inputTuple[0]:02d}{inputTuple[3].value:01d}"
        return returnString

def getAllInputs(buttons, tricks):
    allInputs = []
    for stickX in range(0, 15):
        for stickY in range(0, 15):
            for button in buttons:
                for trick in tricks:
                    allInputs.append((button, stickX, stickY, trick))
    return allInputs

def getInputsIgnoreY(buttons, tricks):
    allInputs = []
    stickY = 7
    for stickX in range(0, 15):
        for button in buttons:
            for trick in tricks:
                allInputs.append((button, stickX, stickY, trick))
    return allInputs

def startSolve(depth):

    with open("files/log.txt", 'w') as file:
        file.write("LOG START\n")

    mkw = pynoko.KHostSystem()
    mkw.configureTimeTrial(pynoko.Course.Luigi_Circuit, pynoko.Character.Funky_Kong, pynoko.Vehicle.Flame_Runner, True)
    mkw.init()

    # much more limited action space during countdown
    buttons = [0, 1]
    tricks = [pynoko.Trick.NoTrick, pynoko.Trick.Up]
    allInputs = getAllInputs(buttons, tricks)
    
    currentNodes = []
    for initInput in allInputs:
        currentNodes.append(StartNode(initInput))
    
    while depth > 0:

        depth -= 1
        
        bestNode = None
        bestCompletion = 0

        for node in currentNodes:
            completion = node.testCompletion(mkw)
            if completion >= bestCompletion:
                bestCompletion = completion
                bestNode = node

        if depth > 0:
            currentNodes = bestNode.getAllDescendants(allInputs)

        logString = f"Completion: {bestCompletion}, Node: {repr(bestNode)}, List Size: {len(currentNodes)}\n"
        print(logString)
        with open("files/log.txt", 'a') as file:
            file.write(logString)

def raceSolve(depth, start):

    with open("files/log.txt", 'w') as file:
        file.write("LOG START\n")

    mkw = pynoko.KHostSystem()
    mkw.configureTimeTrial(pynoko.Course.Luigi_Circuit, pynoko.Character.Funky_Kong, pynoko.Vehicle.Flame_Runner, True)
    mkw.init()

    buttons = [1]
    tricks = [pynoko.Trick.NoTrick]
    allInputs = getInputsIgnoreY(buttons, tricks)
    
    currentNodes = []
    for initInput in allInputs:
        currentNodes.append(RaceNode(initInput))
    
    while depth > 0:

        depth -= 1
        
        bestNode = None
        best = (False, 0)

        for node in currentNodes:
            isFinish, score = node.testCompletion(mkw, start)
            if isFinish > best[0] or (isFinish == best[0] and score > best[1]): 
                best = (isFinish, score)
                bestNode = node

        if depth > 0:
            currentNodes = bestNode.getAllDescendants(allInputs)

        logString = f"Completion/Frames: {best[1]}, Node: {repr(bestNode)}, List Size: {len(currentNodes)}\n"
        print(logString)
        with open("files/log.txt", 'a') as file:
            file.write(logString)

def main():
    node = StartNode(None)
    node.splitPoints = [172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252, 253, 254, 255, 256, 257, 258, 259, 260, 261, 262, 263, 264, 265, 266, 267, 268, 269, 270, 271, 272, 273, 274, 275, 276, 277, 278, 279, 280, 281, 282, 283, 284, 285, 286, 287, 288, 289, 290, 291, 292, 293, 294, 295, 296, 297, 298, 299, 300, 301, 302, 303, 304, 305, 306, 307, 308, 309, 310, 311, 312, 313, 314, 315, 316, 317, 318, 319, 320, 321, 322, 323, 324, 325, 326, 327, 328, 329, 330, 331, 332, 333, 334, 335, 336, 337, 338, 339, 340, 341, 342, 343, 344, 345, 346, 347, 348, 349, 350, 351, 352, 353, 354, 355, 356, 357, 358, 359, 360, 361, 362, 363, 364, 365, 366, 367, 368, 369, 370, 371, 372, 373, 374, 375, 376, 377, 378, 379, 380, 381, 382, 383, 384, 385, 386, 387, 388, 389, 390, 391, 392, 393, 394, 395, 396, 397, 398, 399, 400, 401, 402, 403, 404, 405, 406, 407, 408, 409, 410, 411, 412]
    node.inputs = [(1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (1, 14, 13, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 5, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (1, 5, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 5, 14, pynoko.Trick.NoTrick), (1, 5, 14, pynoko.Trick.Up), (1, 5, 14, pynoko.Trick.Up), (1, 5, 14, pynoko.Trick.NoTrick), (1, 5, 13, pynoko.Trick.Up), (1, 5, 14, pynoko.Trick.Up), (1, 5, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (0, 8, 14, pynoko.Trick.Up), (0, 14, 14, pynoko.Trick.Up), (0, 14, 14, pynoko.Trick.NoTrick), (0, 14, 14, pynoko.Trick.Up), (0, 14, 14, pynoko.Trick.NoTrick), (0, 14, 14, pynoko.Trick.NoTrick), (0, 14, 14, pynoko.Trick.Up), (0, 5, 14, pynoko.Trick.Up), (0, 14, 14, pynoko.Trick.Up), (0, 5, 14, pynoko.Trick.NoTrick), (0, 5, 14, pynoko.Trick.Up), (0, 8, 14, pynoko.Trick.NoTrick), (0, 8, 14, pynoko.Trick.Up), (0, 8, 14, pynoko.Trick.Up), (0, 8, 14, pynoko.Trick.NoTrick), (0, 5, 14, pynoko.Trick.NoTrick), (0, 8, 14, pynoko.Trick.NoTrick), (0, 8, 13, pynoko.Trick.NoTrick), (0, 14, 14, pynoko.Trick.NoTrick), (0, 14, 13, pynoko.Trick.NoTrick), (1, 8, 14, pynoko.Trick.NoTrick), (1, 8, 13, pynoko.Trick.NoTrick), (0, 5, 14, pynoko.Trick.NoTrick), (0, 5, 13, pynoko.Trick.NoTrick), (0, 5, 14, pynoko.Trick.Up), (0, 5, 14, pynoko.Trick.NoTrick), (0, 5, 14, pynoko.Trick.Up), (0, 5, 14, pynoko.Trick.NoTrick), (0, 5, 14, pynoko.Trick.NoTrick), (0, 5, 14, pynoko.Trick.Up), (0, 8, 13, pynoko.Trick.Up), (0, 8, 14, pynoko.Trick.Up), (0, 8, 14, pynoko.Trick.NoTrick), (0, 5, 14, pynoko.Trick.Up), (0, 5, 14, pynoko.Trick.NoTrick), (1, 8, 14, pynoko.Trick.Up), (1, 8, 14, pynoko.Trick.NoTrick), (0, 5, 14, pynoko.Trick.Up), (0, 8, 14, pynoko.Trick.Up), (0, 5, 14, pynoko.Trick.Up), (0, 8, 14, pynoko.Trick.Up), (0, 8, 14, pynoko.Trick.NoTrick), (0, 8, 13, pynoko.Trick.NoTrick), (0, 8, 14, pynoko.Trick.Up), (0, 14, 14, pynoko.Trick.Up), (1, 5, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (0, 5, 14, pynoko.Trick.Up), (0, 14, 14, pynoko.Trick.Up), (0, 14, 14, pynoko.Trick.Up), (0, 14, 14, pynoko.Trick.NoTrick), (0, 5, 14, pynoko.Trick.NoTrick), (0, 5, 14, pynoko.Trick.Up), (0, 5, 14, pynoko.Trick.Up), (0, 5, 14, pynoko.Trick.NoTrick), (1, 5, 14, pynoko.Trick.NoTrick), (1, 5, 14, pynoko.Trick.Up), (1, 5, 14, pynoko.Trick.NoTrick), (1, 8, 14, pynoko.Trick.NoTrick), (1, 8, 13, pynoko.Trick.NoTrick), (1, 8, 13, pynoko.Trick.NoTrick), (1, 8, 14, pynoko.Trick.NoTrick), (1, 8, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (1, 5, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 5, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (1, 5, 14, pynoko.Trick.Up), (1, 5, 14, pynoko.Trick.NoTrick), (1, 5, 13, pynoko.Trick.Up), (1, 5, 14, pynoko.Trick.Up), (1, 5, 14, pynoko.Trick.Up), (1, 5, 14, pynoko.Trick.NoTrick), (1, 5, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (1, 8, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.Up), (1, 14, 14, pynoko.Trick.NoTrick), (1, 8, 14, pynoko.Trick.NoTrick), (1, 8, 14, pynoko.Trick.Up), (1, 8, 14, pynoko.Trick.Up), (1, 8, 14, pynoko.Trick.NoTrick), (1, 9, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.NoTrick), (1, 8, 14, pynoko.Trick.NoTrick), (1, 14, 13, pynoko.Trick.NoTrick), (1, 5, 14, pynoko.Trick.Up), (1, 5, 14, pynoko.Trick.NoTrick), (1, 0, 14, pynoko.Trick.NoTrick), (1, 5, 14, pynoko.Trick.Up), (1, 5, 14, pynoko.Trick.NoTrick), (1, 5, 14, pynoko.Trick.Up), (1, 5, 14, pynoko.Trick.NoTrick), (1, 5, 14, pynoko.Trick.NoTrick), (1, 5, 14, pynoko.Trick.Up), (1, 0, 13, pynoko.Trick.NoTrick), (1, 14, 14, pynoko.Trick.Up), (1, 5, 14, pynoko.Trick.NoTrick), (1, 5, 13, pynoko.Trick.NoTrick), (1, 0, 14, pynoko.Trick.NoTrick), (1, 5, 14, pynoko.Trick.NoTrick), (1, 0, 13, pynoko.Trick.NoTrick), (1, 0, 14, pynoko.Trick.NoTrick)]

    #playback(node)
    raceSolve(1000, node)

if __name__ == "__main__":
    main()