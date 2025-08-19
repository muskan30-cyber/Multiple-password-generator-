#include<iostream.h>
#include<conio.h>
#include<stdlib.h>
#include<string.h>
#include<time.h>

void generatePassword(int len,int up,int low,int dig,int symb){
char uppercase[]="ABCDEFGHIJKLMNOPQRSTUVWXYZ";
char lowercase[]="abcdefghijklmnopqrstuvwxyz";
char digit[]="0123456789";
char special[]="!@#$%^&*()_+-={}[]:;<>,.?/|";
char allchars[200]="";

if (up){
strcat(allchars,uppercase);
}

if (low){
strcat(allchars,lowercase);
}

if (dig){
strcat(allchars,digit);
}

if (symb){
strcat(allchars,special);
}

int total= strlen(allchars);

if (total ==0){
cout << "error: you must select at least one character type.";
return;
}

cout<<"generated password: ";
for(int i=0;i<len;i++){
int randomIndex = rand()%total;
cout<< allchars[randomIndex];
}
}

void main(){
clrscr();
srand(time(0));

int len;
char upper, lower, digit, symbol;

do{
cout<<"enter desired password length (min 4, max 50): ";
cin>>len;
if (len<4 ||len >50)
cout<<"invalid.try again";
}while (len<4 || len>50);

cout<<"include UPPERCASE letter (y/n)";
cin>>upper;

cout<<"include lowercase letters (y/n)";
cin>>lower;

cout<<"include digits (y/n)";
cin>>digit;

cout<<"include symbols (y/n)";
cin>>symbol;

int u=(upper == 'y'|| upper =='Y');
int l=(lower == 'y'|| lower =='Y');
int d=(digit == 'y'|| digit =='Y');
int s=(symbol == 'y'|| symbol =='Y');

int count;
cout<<"how many passwords do you want to generate?: ";
cin>>count;

for (int i=1; i<=count;i++){
cout<<"\npassword"<<i<<": ";
generatePassword(len,u,l,d,s);
}

getch();

}